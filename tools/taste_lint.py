#!/usr/bin/env python3
"""Heuristic anti-slop lint for Flutter Dart code (Flutter Taste).

The skills are instructions; this is the cheap enforcement layer.
It flags the patterns the skills ban, in widget code:

- hard-coded colors: `Color(0x...)`, `Colors.<name>` (except
  `Colors.transparent`) — use colorScheme/AppTokens
- hard-coded font sizes / family / letter-spacing / line-height
- hard-coded radius literals
- off-token spacing: numeric literals in `EdgeInsets.*`,
  `EdgeInsetsDirectional.*`, `SizedBox`, spacing named arguments
- gradients, shadows, elevation, backdrop blur (glassmorphism)
- emoji used as icons in string literals
- non-allowlisted `CupertinoColors.*` (systemBlue-by-default)

Theme/token files are exempt only by exact stem (`app_theme.dart`,
`theme.dart`, `tokens.dart`, `colors.dart`, …) — a screen named
`checkout_theme.dart` is not exempt. A file can opt out with a
`// taste-lint: ignore-file` comment in its first five lines (the
deliberate Before examples do), one line with a trailing
`// taste-lint: ignore`, or the next line with
`// taste-lint: ignore-next-line`. Markers inside strings or block
comments do not count.

This is a grep-grade heuristic, not an analyzer: it can false-
positive on strings/comments and cannot see through variables.
Treat findings as review prompts, not proof.

Usage:
    python3 taste_lint.py lib/ [more paths...] [--strict] [--json]

Exit code: 0 clean (or findings without --strict), 1 findings with
--strict, 2 usage error.
"""
import argparse
import json
import os
import re
import sys

RULES = [
    ("hardcoded-color",
     re.compile(r"\bColor\s*\(\s*(?:0x[0-9a-fA-F]{6,8}|\d)"
                r"|\bColor\s*\.\s*(?:fromARGB|fromRGBO|new)\b"
                r"|\b(?:HSLColor|HSVColor)\s*\.\s*fromA(?:HSL|HSV)\b"
                r"|\b(?:MaterialColor|ColorSwatch)\s*\("),
     "use Theme.of(context).colorScheme or AppTokens"),
    ("hardcoded-radius",
     re.compile(r"BorderRadius\s*\.\s*circular\s*\(\s*\d"
                r"|Radius\s*\.\s*(?:circular|elliptical)\s*\(\s*\d"),
     "use AppTokens radius tokens (radiusSm/Md/Lg/Full)"),
    ("material-color",
     re.compile(r"\bColors\s*\.\s*(?!transparent\b)[a-zA-Z]+"),
     "use colorScheme roles, not Colors.*"),
    ("cupertino-color",
     re.compile(r"\bCupertinoColors\s*\.\s*(?!(?:systemBackground|"
                r"secondarySystemBackground|tertiarySystemBackground|"
                r"label|secondaryLabel|tertiaryLabel|separator|"
                r"opaqueSeparator|transparent)\b)[a-zA-Z]+"),
     "use allowlisted Cupertino semantic colors or brand token, "
     "not systemBlue/systemPurple by default"),
    ("hardcoded-font-size", re.compile(r"fontSize\s*:\s*\d"),
     "use textTheme slots, not fontSize literals"),
    ("hardcoded-font-family",
     re.compile(r"fontFamily\s*:\s*(?![A-Za-z_$])"),
     "set fontFamily once in the theme"),
    ("hardcoded-letter-spacing",
     re.compile(r"letterSpacing\s*:\s*-?\d"),
     "use a token (e.g. AppTokens.letterSpacingEyebrow)"),
    ("hardcoded-line-height",
     re.compile(r"(?<![\w.])height\s*:\s*\d+\.\d+"),
     "line-height belongs in textTheme, not per-widget"),
    ("gradient",
     re.compile(r"\b(?:Linear|Radial|Sweep)Gradient\b"
                r"|\bGradient\s*\.\s*(?:linear|radial)\b"),
     "gradients are a slop tell unless the brand brief asks"),
    ("shadow",
     re.compile(r"\bBoxShadow\b|\bShadow\s*\(|kElevationToShadow"
                r"|elevation\s*:\s*[1-9]"),
     "flat + 1px outline by default; one shadow level max"),
    ("glassmorphism",
     re.compile(r"\bBackdropFilter\b|ImageFilter\s*\.\s*blur\b"),
     "no glassmorphism unless the brand brief asks"),
    ("icon-size",
     re.compile(r"\bIcon\s*\([^)]*?size\s*:\s*(?!(?:20|24|40)(?:\.0)?\b)\d"),
     "icon sizes are 20/24 (40 only for empty-state hero)"),
    ("off-token-spacing-arg",
     re.compile(r"\b(?:spacing|runSpacing|crossAxisSpacing|"
                r"mainAxisSpacing|indent|endIndent|dimension)\s*:\s*"
                r"(?!0(?:\.0)?\b)\d"),
     "use AppTokens spacing tokens"),
]
SPACING_START_RE = re.compile(
    r"\b(?:EdgeInsets(?:Directional)?\s*\.\s*"
    r"(?:all|only|symmetric|fromLTRB|fromSTEB)"
    r"|SizedBox(?:\s*\.\s*(?:square|fromSize))?)\s*\(")
NUMBER_RE = re.compile(
    r"(?<![\w.])(?:0x[0-9a-fA-F]+|\d+(?:\.\d+)?(?:[eE][+-]?\d+)?"
    r"|\.\d+)(?![\w])")
EMOJI_RE = re.compile(
    "[\U0001F000-\U0001FAFF\u2300-\u23FF\u2B00-\u2BFF\uFE0F]"
    r"|\\u\{(?:1f|2[0-9a-f])[0-9a-f]{2,4}\}", re.I)
EXEMPT_NAME = re.compile(
    r"^(?:app_?theme|theme|app_?tokens|tokens|app_?colors?|colors?)"
    r"\.dart$", re.I)
TOKEN_RE = re.compile(
    r"AppTokens\.(?:space\w+|radius\w+|minTouchTarget|"
    r"letterSpacing\w+)(?:\s*[*/]\s*\d+(?:\.\d+)?)?")


IGNORE_FILE_RE = re.compile(r"^\s*//\s*taste-lint:\s*ignore-file\b")
IGNORE_LINE_RE = re.compile(r"//\s*taste-lint:\s*ignore\b(?!-file|-next-line)")
IGNORE_NEXT_RE = re.compile(r"^\s*//\s*taste-lint:\s*ignore-next-line\b")
STRING_RE = re.compile(
    r"r?'''[\s\S]*?'''|r?\"\"\"[\s\S]*?\"\"\""
    r"|r?'(?:\\.|[^\'\\\n])*'|r?\"(?:\\.|[^\"\\\n])*\"")


def _blank(text, pattern):
    return pattern.sub(
        lambda m: "".join("\n" if c == "\n" else " " for c in m.group(0)),
        text)


def _code_only(text):
    """Blank block comments and string literals, preserving offsets
    and line numbers, so markers/rules inside them cannot fire or
    suppress. (Emoji scanning uses the original text.)"""
    text = _blank(text, re.compile(r"/\*[\s\S]*?\*/"))
    return _blank(text, STRING_RE)


def _ignored_lines(code_lines):
    ignored = set()
    for n, line in enumerate(code_lines, 1):
        if IGNORE_LINE_RE.search(line):
            ignored.add(n)
        if IGNORE_NEXT_RE.search(line):
            ignored.add(n + 1)
    return ignored


def _balanced_args(text, open_paren):
    depth = 0
    for i in range(open_paren, len(text)):
        if text[i] == "(":
            depth += 1
        elif text[i] == ")":
            depth -= 1
            if depth == 0:
                return text[open_paren + 1:i], i
    return text[open_paren + 1:], len(text)


def lint_text(text, path="<text>"):
    findings = []
    code = _code_only(text)
    code_lines = code.splitlines()
    # Opt-out must be a real comment near the top of the file —
    # a marker inside a string/block comment, or at EOF after the
    # slop, does not count.
    for line in code_lines[:5]:
        if IGNORE_FILE_RE.search(line):
            return findings
        if line.strip() and not line.strip().startswith("//"):
            break  # marker after code does not exempt the file
    exempt = bool(EXEMPT_NAME.search(os.path.basename(path)))
    lines = text.splitlines()
    ignored = _ignored_lines(code_lines)

    def add(lineno, rule, snippet, fix):
        findings.append({"path": path, "line": lineno, "rule": rule,
                         "text": " ".join(snippet.split())[:120],
                         "fix": fix})

    if not exempt:
        for rule, pattern, fix in RULES:
            for m in pattern.finditer(code):
                lineno = code.count("\n", 0, m.start()) + 1
                if lineno in ignored:
                    continue
                if code_lines[lineno - 1].strip().startswith("//"):
                    continue
                add(lineno, rule, lines[lineno - 1].strip(), fix)
        for m in SPACING_START_RE.finditer(code):
            args, close = _balanced_args(code, m.end() - 1)
            start_line = code.count("\n", 0, m.start()) + 1
            end_line = code.count("\n", 0, close) + 1
            if any(n in ignored
                   for n in range(start_line, end_line + 1)):
                continue
            if code_lines[start_line - 1].strip().startswith("//"):
                continue
            # Token arithmetic (AppTokens.spaceXxl * 2) is on-token;
            # strip known tokens so multipliers are not flagged.
            # Unknown members (AppTokens.whatever) stay and flag.
            cleaned = TOKEN_RE.sub("", args)
            for num in NUMBER_RE.finditer(cleaned):
                try:
                    value = float(num.group(0))
                except ValueError:
                    value = 1.0  # hex literal
                if value != 0:
                    add(start_line, "off-token-spacing",
                        code[m.start():close + 1],
                        "use AppTokens spacing tokens")
                    break
    # Emoji: scan original text (strings included) but not lines
    # that are pure comments in code view.
    for lineno, line in enumerate(lines, 1):
        if lineno in ignored:
            continue
        if lineno <= len(code_lines) and \
                code_lines[lineno - 1].strip().startswith("//"):
            continue
        if EMOJI_RE.search(line) and ("'" in line or '"' in line
                                      or "\\u{" in line):
            add(lineno, "emoji-icon", line.strip(),
                "use one icon family, never emoji as icons")
    findings.sort(key=lambda f: (f["line"], f["rule"]))
    return findings


def collect(paths):
    files = []
    for path in paths:
        if os.path.isdir(path) and not os.path.islink(path):
            for root, dirs, names in os.walk(path):
                dirs[:] = [d for d in dirs
                           if d not in (".dart_tool", "build")
                           and not d.startswith(".")
                           and not os.path.islink(os.path.join(root, d))]
                for n in names:
                    full = os.path.join(root, n)
                    if (n.lower().endswith(".dart")
                            and not n.endswith((".g.dart", ".freezed.dart"))
                            and not os.path.islink(full)):
                        files.append(full)
        elif path.lower().endswith(".dart"):
            if os.path.islink(path):
                raise ValueError(f"refusing to lint symlinked file: {path}")
            if not os.path.isfile(path):
                raise ValueError(f"not a Dart file or directory: {path}")
            files.append(path)
        else:
            raise ValueError(f"not a Dart file or directory: {path}")
    return sorted(files)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("paths", nargs="+", help="Dart files or directories")
    ap.add_argument("--strict", action="store_true",
                    help="exit 1 when findings exist")
    ap.add_argument("--json", action="store_true", help="JSON output")
    args = ap.parse_args(argv)
    try:
        files = collect(args.paths)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    findings = []
    for path in files:
        try:
            if os.path.getsize(path) > 5_000_000:
                print(f"error: {path}: file too large to lint "
                      "(>5 MB)", file=sys.stderr)
                return 2
            with open(path, encoding="utf-8", errors="replace") as f:
                findings.extend(lint_text(f.read(), path))
        except OSError as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"{f['path']}:{f['line']} [{f['rule']}] {f['text']}")
            print(f"    fix: {f['fix']}")
        print(f"taste-lint: {len(findings)} finding(s) in "
              f"{len(files)} file(s)")
    return 1 if findings and args.strict else 0


if __name__ == "__main__":
    raise SystemExit(main())
