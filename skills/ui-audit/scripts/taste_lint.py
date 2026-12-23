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
- the same literals hidden behind simple variables:
  `final pad = 13; EdgeInsets.all(pad)`,
  `const brand = Color(0xFF7C3AED); color: brand`, alias chains
  (`final c = brand;`), simple function/getter returns
  (`Color brand() => Color(...); color: brand()`), and cross-file
  top-level / `static const` constants imported by the linted file
  (`Palette.brand`, prefixed imports included). Lint the whole
  `lib/` tree (or a file; its relative imports are followed for
  definitions) so cross-file constants resolve. Constants defined
  in exempt theme/token files stay clean — that is where literals
  belong.

Style profile: `--profile expressive` (or `--design-md DESIGN.md`,
which reads its `## Style` profile) stops flagging gradients and
glassmorphism, because an expressive brand declared them. Every
other rule still applies. Default is clean.

Theme/token files are exempt only by exact stem (`app_theme.dart`,
`theme.dart`, `tokens.dart`, `colors.dart`, …) — a screen named
`checkout_theme.dart` is not exempt. A file can opt out with a
`// taste-lint: ignore-file` comment in its first five lines (the
deliberate Before examples do), one line with a trailing
`// taste-lint: ignore`, or the next line with
`// taste-lint: ignore-next-line`. Markers inside strings or block
comments do not count.

This is a grep-grade heuristic, not an analyzer: tracking covers
simple single-assignment variables, alias chains, arrow/single-
return functions and getters, and imported top-level/static
constants. Reassigned or multiply-declared names are dropped
rather than guessed; values computed at runtime, returned through
complex bodies, or defined in packages outside the linted tree
are not tracked. Treat findings as review prompts, not proof.

Usage:
    python3 taste_lint.py lib/ [more paths...] [--strict] [--json]
                          [--profile clean|expressive]
                          [--design-md DESIGN.md]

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



def _top_level(args):
    """Blank nested (), [], {} segments so a SizedBox wrapping a
    padded child is not blamed for the child's spacing literal."""
    out = []
    depth = 0
    for ch in args:
        if ch in "([{":
            depth += 1
            out.append(" ")
        elif ch in ")]}":
            depth = max(0, depth - 1)
            out.append(" ")
        else:
            out.append(ch if depth == 0 else " ")
    return "".join(out)


DECL_RE = re.compile(
    r"(?:^|[;{}])\s*"
    r"(?:(?:static|late)\s+)?(?:const\s+|final\s+|var\s+)?"
    r"(?:[A-Z][\w<>?, ]*?\s+|double\s+|int\s+|num\s+)?"
    r"([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*(?:\(\))?)\s*=\s*([^;]+);", re.M)
NUMERIC_LITERAL_RE = re.compile(r"^-?\d+(?:\.\d+)?$")
IDENT_RE = re.compile(r"^[A-Za-z_$][\w$]*$")


def _classify_expr(expr):
    """Category of a literal-ish expression, or None."""
    e = expr.strip()
    if NUMERIC_LITERAL_RE.match(e):
        return ("numeric", float(e))
    if re.search(r"\b(?:Linear|Radial|Sweep)Gradient\b", e):
        return ("gradient", None)
    if re.search(r"\bBackdropFilter\b|ImageFilter\s*\.\s*blur\b", e):
        return ("glassmorphism", None)
    if re.search(r"\bColor\s*\(|\bColor\s*\.\s*(?:fromARGB|fromRGBO)"
                 r"|\b(?:HSLColor|HSVColor)\b"
                 r"|\bColors\s*\.\s*(?!transparent\b)[a-zA-Z]+"
                 r"|\bCupertinoColors\s*\.\s*(?!(?:systemBackground|"
                 r"secondarySystemBackground|tertiarySystemBackground|"
                 r"label|secondaryLabel|tertiaryLabel|separator|"
                 r"opaqueSeparator|transparent)\b)[a-zA-Z]+", e):
        return ("color", None)
    if re.search(r"BorderRadius\s*\.\s*circular\s*\(\s*\d"
                 r"|Radius\s*\.\s*(?:circular|elliptical)\s*\(\s*\d", e):
        return ("radius", None)
    return None


FUNC_RE = re.compile(
    r"(?:^|[;{}])\s*(?:static\s+)?"
    r"(?:[A-Z][\w<>?, ]*?\s+|double\s+|int\s+|num\s+)?"
    r"([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*(?:\(\))?)\s*\([^)]*\)\s*=>\s*([^;]+);", re.M)
FUNC_BODY_RE = re.compile(
    r"(?:^|[;{}])\s*(?:static\s+)?"
    r"(?:[A-Z][\w<>?, ]*?\s+|double\s+|int\s+|num\s+)?"
    r"([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*(?:\(\))?)\s*\([^)]*\)\s*\{\s*return\s+([^;]+);\s*\}",
    re.M)
GETTER_RE = re.compile(
    r"(?:^|[;{}])\s*(?:static\s+)?"
    r"(?:[A-Z][\w<>?, ]*?\s+|double\s+|int\s+|num\s+)?get\s+"
    r"([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*(?:\(\))?)\s*=>\s*([^;]+);", re.M)
QUAL_IDENT_RE = re.compile(
    r"^[A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*(?:\(\))?$")
REASSIGN_RE = re.compile(
    r"(?:^|[;{}])\s*([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*(?:\(\))?)\s*"
    r"(?:\+\+|--|\+=|-=|\*=|/=|=(?![=>]))", re.M)


def _resolve_raw(raw, external=None):
    """raw: name -> (expr, line, src). Resolve alias chains and
    literal classification; external is an already-resolved index
    aliases may point into. Returns name -> (cat, value, line, src)."""
    external = external or {}
    tracked = {}
    for _ in range(len(raw) + 1):
        progressed = False
        for name, (expr, line, src) in raw.items():
            if name in tracked:
                continue
            e = expr.strip()
            if QUAL_IDENT_RE.match(e):
                hit = tracked.get(e) or external.get(e)
                if hit:
                    tracked[name] = (hit[0], hit[1], line, src)
                    progressed = True
                    continue
            hit = _classify_expr(e)
            if hit:
                tracked[name] = (hit[0], hit[1], line, src)
                progressed = True
        if not progressed:
            break
    return tracked


def _track_variables(code, external=None):
    """name -> (category, value, definition_line, src) for simple
    same-file declarations, resolving alias chains. Token-derived
    values (AppTokens.*, colorScheme.*) classify as None = clean.
    Multiply-declared or reassigned names are dropped."""
    raw = {}
    ambiguous = set()
    for m in DECL_RE.finditer(code):
        name, expr = m.group(1), m.group(2).strip()
        if name in ("if", "for", "while", "return"):
            continue
        line = code.count("\n", 0, m.start(1)) + 1
        if name in raw and raw[name][0] != expr:
            ambiguous.add(name)
        raw[name] = (expr, line, None)
    for pattern, suffix in ((FUNC_RE, "()"), (FUNC_BODY_RE, "()"),
                            (GETTER_RE, "")):
        for m in pattern.finditer(code):
            name = m.group(1)
            if name in ("if", "for", "while", "switch", "catch"):
                continue
            line = code.count("\n", 0, m.start(1)) + 1
            raw[name + suffix] = (m.group(2).strip(), line, None)
    for name in ambiguous:
        raw.pop(name, None)
    tracked = _resolve_raw(raw, external)
    for m in REASSIGN_RE.finditer(code):
        tracked.pop(m.group(1), None)
    return tracked


def _imports(text):
    """[(uri, prefix-or-None)] from import directives."""
    return [(m.group(1), m.group(2)) for m in re.finditer(
        r"^\s*import\s+['\"]([^'\"]+)['\"]"
        r"(?:\s+as\s+([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*(?:\(\))?))?", text, re.M)]


def _resolve_import(importer, uri):
    if uri.startswith("dart:"):
        return None
    if uri.startswith("package:"):
        rest = uri[len("package:"):]
        if "/" not in rest:
            return None
        return os.path.normpath(os.path.join("lib", rest.split("/", 1)[1]))
    return os.path.normpath(os.path.join(os.path.dirname(importer), uri))


def _import_matches(importer, uri, srcpath):
    resolved = _resolve_import(importer, uri)
    if not resolved:
        return False
    src = os.path.normpath(srcpath)
    return src == resolved or src.endswith(os.sep + resolved)


CLASS_RE = re.compile(
    r"\b(?:class|mixin|extension)\s+([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*(?:\(\))?)[^{]*\{")
CROSS_DECL_RE = re.compile(
    r"(?:^|[;{}])\s*((?:static\s+)?(?:const|final)\s+)?"
    r"(?:[A-Z][\w<>?, ]*?\s+|double\s+|int\s+|num\s+)?"
    r"([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*(?:\(\))?)\s*=\s*([^;]+);", re.M)


def _brace_depths(code):
    depths = [0] * (len(code) + 1)
    depth = 0
    for i, ch in enumerate(code):
        depths[i] = depth
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth = max(0, depth - 1)
    depths[len(code)] = depth
    return depths


def _class_spans(code):
    """[(name, open_brace_index, close_brace_index)]"""
    spans = []
    for m in CLASS_RE.finditer(code):
        open_i = m.end() - 1
        depth = 0
        for i in range(open_i, len(code)):
            if code[i] == "{":
                depth += 1
            elif code[i] == "}":
                depth -= 1
                if depth == 0:
                    spans.append((m.group(1), open_i, i))
                    break
    return spans


def _extract_definitions(text, path):
    """Cross-file-visible definitions: top-level const/final,
    static const/final class fields, top-level/static arrow or
    single-return functions and getters. Exempt theme/token files
    and ignore-file files export nothing (literals belong there)."""
    if EXEMPT_NAME.search(os.path.basename(path)):
        return {}
    code = _code_only(text)
    for line in code.splitlines()[:5]:
        if IGNORE_FILE_RE.search(line):
            return {}
        if line.strip() and not line.strip().startswith("//"):
            break
    depths = _brace_depths(code)
    spans = _class_spans(code)

    def owner(pos):
        best = None
        for name, open_i, close_i in spans:
            if open_i < pos < close_i and \
                    (best is None or open_i > best[1]):
                best = (name, open_i)
        return best[0] if best else None

    raw = {}
    for m in CROSS_DECL_RE.finditer(code):
        mods, name, expr = m.group(1) or "", m.group(2), m.group(3)
        if name in ("if", "for", "while", "return"):
            continue
        pos = m.start(2)
        depth = depths[pos]
        cls = owner(pos)
        if depth == 0 and cls is None:
            if not re.search(r"\b(?:const|final)\b", mods):
                continue
            key = name
        elif cls is not None and depth == 1:
            if "static" not in mods:
                continue
            key = f"{cls}.{name}"
        else:
            continue
        line = code.count("\n", 0, pos) + 1
        raw[key] = (expr.strip(), line, path)
    for pattern, suffix in ((FUNC_RE, "()"), (FUNC_BODY_RE, "()"),
                            (GETTER_RE, "")):
        for m in pattern.finditer(code):
            name = m.group(1)
            if name in ("if", "for", "while", "switch", "catch", "main"):
                continue
            pos = m.start(1)
            depth = depths[pos]
            cls = owner(pos)
            if depth == 0 and cls is None:
                key = name + suffix
            elif cls is not None and depth == 1:
                # Only static members are reachable as Class.name.
                before = code[max(0, pos - 40):pos]
                if "static" not in before.split(";")[-1].split("{")[-1] \
                        .split("}")[-1]:
                    continue
                key = f"{cls}.{name}{suffix}"
            else:
                continue
            line = code.count("\n", 0, pos) + 1
            raw[key] = (m.group(2).strip(), line, path)
    return raw


def build_external_index(texts):
    """texts: {path: source}. Returns resolved cross-file index
    name -> (category, value, line, srcpath). Names defined with
    conflicting values in more than one file are dropped."""
    raw = {}
    ambiguous = set()
    for path, text in texts.items():
        for key, val in _extract_definitions(text, path).items():
            if key in raw and raw[key][0] != val[0]:
                ambiguous.add(key)
            else:
                raw.setdefault(key, val)
    for key in ambiguous:
        raw.pop(key, None)
    return _resolve_raw(raw)


def _effective_external(text, path, external):
    """External entries actually imported by this file, keyed as
    they appear in code (plain, Class.name, prefix.name,
    prefix.Class.name)."""
    if not external:
        return {}
    imports = _imports(text)
    eff = {}
    for key, val in external.items():
        if val[3] == path:
            continue
        for uri, prefix in imports:
            if _import_matches(path, uri, val[3]):
                eff[key] = val
                if prefix:
                    eff[f"{prefix}.{key}"] = val
                break
    return eff


# (context regex with one group = variable name, category, rule, fix)
VAR_CONTEXTS = [
    (re.compile(r"\bfontSize\s*:\s*([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*(?:\(\))?)"),
     "numeric", "hardcoded-font-size",
     "use textTheme slots, not fontSize literals (via variable)"),
    (re.compile(r"\bletterSpacing\s*:\s*([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*(?:\(\))?)"),
     "numeric", "hardcoded-letter-spacing",
     "use a token, not a letterSpacing literal (via variable)"),
    (re.compile(r"\b(?:spacing|runSpacing|crossAxisSpacing|"
                r"mainAxisSpacing|indent|endIndent|dimension)"
                r"\s*:\s*([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*(?:\(\))?)"),
     "numeric", "off-token-spacing-arg",
     "use AppTokens spacing tokens (via variable)"),
    (re.compile(r"BorderRadius\s*\.\s*circular\s*\(\s*"
                r"([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*(?:\(\))?)"),
     "numeric", "hardcoded-radius",
     "use AppTokens radius tokens (via variable)"),
    (re.compile(r"\b(?:color|backgroundColor|foregroundColor|"
                r"fillColor|iconColor|textColor|borderColor)"
                r"\s*:\s*([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*(?:\(\))?)"),
     "color", "hardcoded-color",
     "use colorScheme/AppTokens, not a literal color (via variable)"),
    (re.compile(r"\bgradient\s*:\s*([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*(?:\(\))?)"),
     "gradient", "gradient",
     "gradients are a slop tell unless the brand brief asks "
     "(via variable)"),
    (re.compile(r"\bchild\s*:\s*([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*(?:\(\))?)"),
     "glassmorphism", "glassmorphism",
     "no glassmorphism unless the brand brief asks (via variable)"),
]


def lint_text(text, path="<text>", profile="clean", external=None):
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

    seen = set()

    def add(lineno, rule, snippet, fix):
        key = (lineno, rule, " ".join(snippet.split())[:120])
        if key in seen:
            return
        seen.add(key)
        findings.append({"path": path, "line": lineno, "rule": rule,
                         "text": " ".join(snippet.split())[:120],
                         "fix": fix})

    expressive = profile == "expressive"
    if not exempt:
        for rule, pattern, fix in RULES:
            if expressive and rule in ("gradient", "glassmorphism"):
                continue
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
            cleaned = TOKEN_RE.sub("", _top_level(args))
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
        eff_external = _effective_external(text, path, external)
        tracked = _track_variables(code, eff_external)
        tracked = {**eff_external, **tracked}
        if tracked:
            for pattern, category, rule, fix in VAR_CONTEXTS:
                if expressive and rule in ("gradient", "glassmorphism"):
                    continue
                for m in pattern.finditer(code):
                    hit = tracked.get(m.group(1))
                    if not hit or hit[0] != category:
                        continue
                    if category == "numeric" and hit[1] == 0:
                        continue
                    lineno = code.count("\n", 0, m.start()) + 1
                    if lineno in ignored:
                        continue
                    if code_lines[lineno - 1].strip().startswith("//"):
                        continue
                    where = (f"defined in {hit[3]}:{hit[2]}" if hit[3]
                             else f"defined line {hit[2]}")
                    add(lineno, rule,
                        f"[{m.group(1)} {where}] " +
                        lines[lineno - 1].strip(),
                        fix)
            # Numeric variables inside EdgeInsets/SizedBox args.
            for m in SPACING_START_RE.finditer(code):
                args, close = _balanced_args(code, m.end() - 1)
                start_line = code.count("\n", 0, m.start()) + 1
                if start_line in ignored:
                    continue
                for ident in re.finditer(
                        r"[A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*"
                        r"(?:\(\))?", _top_level(args)):
                    hit = tracked.get(ident.group(0))
                    if hit and hit[0] == "numeric" and hit[1] != 0:
                        where = (f"defined in {hit[3]}:{hit[2]}"
                                 if hit[3] else f"defined line {hit[2]}")
                        add(start_line, "off-token-spacing",
                            f"[{ident.group(0)} {where}] " +
                            code[m.start():close + 1],
                            "use AppTokens spacing tokens (via variable)")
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
    ap.add_argument("--profile", choices=("clean", "expressive"),
                    default=None,
                    help="style profile; expressive stops flagging "
                         "declared gradients/glass")
    ap.add_argument("--design-md", metavar="PATH",
                    help="read the style profile from DESIGN.md "
                         "(## Style / profile:)")
    args = ap.parse_args(argv)
    profile = args.profile or "clean"
    if args.design_md:
        try:
            with open(args.design_md, encoding="utf-8") as f:
                design_text = f.read()
        except OSError as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        m = re.search(r"(?im)^\s*[-*]?\s*profile\s*[:=]\s*"
                      r"(clean|expressive)\b", design_text)
        if m and not args.profile:
            profile = m.group(1).lower()
    try:
        files = collect(args.paths)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    texts = {}
    queue = list(files)
    while queue and len(texts) < 500:
        path = queue.pop(0)
        if path in texts:
            continue
        try:
            if os.path.getsize(path) > 5_000_000:
                print(f"error: {path}: file too large to lint "
                      "(>5 MB)", file=sys.stderr)
                return 2
            with open(path, encoding="utf-8", errors="replace") as f:
                texts[path] = f.read()
        except OSError as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        # Follow imports for cross-file constant definitions only;
        # imported files are not themselves linted unless listed.
        for uri, _prefix in _imports(texts[path]):
            resolved = _resolve_import(path, uri)
            if resolved and resolved not in texts \
                    and os.path.isfile(resolved) \
                    and not os.path.islink(resolved):
                queue.append(resolved)
    external = build_external_index(texts)
    findings = []
    for path in files:
        findings.extend(lint_text(texts[path], path, profile, external))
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
