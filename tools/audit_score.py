#!/usr/bin/env python3
"""Mechanical ceiling for a ui-audit score (Flutter Taste).

The ui-audit rubric is a judgment call; this script makes the
mechanical part deterministic. It runs taste_lint over the given
Dart files, maps findings to rubric categories with fixed
deductions (same table as skills/ui-audit/SKILL.md), counts a few
code-visible facts (distinct fontSize literals, IconButtons
without tooltip, presence of empty/error/loading state code), and
reports:

- mechanical deductions per category
- score_ceiling = 100 - mechanical deductions

The final audit score may not exceed the ceiling unless a finding
is explicitly dismissed with a reason in the audit. Visual
categories (hierarchy, real contrast ratios, whether states look
right) are NOT assessed here — the ceiling is a cap, not a score.
A clean mechanical pass does not prove taste.

Usage:
    python3 audit_score.py lib/ [--json] [--profile expressive]
                           [--design-md DESIGN.md]

Exit code: 0 always (report only), 2 usage error.
Zero dependencies, Python 3.10+.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import taste_lint as lint

# rule -> (category, points per finding, per-rule cap)
DEDUCTIONS = {
    "hardcoded-color": ("color", 2, 8),
    "material-color": ("color", 2, 8),
    "cupertino-color": ("color", 2, 4),
    "gradient": ("color", 4, 4),
    "hardcoded-font-size": ("typography", 2, 6),
    "hardcoded-font-family": ("typography", 3, 3),
    "hardcoded-letter-spacing": ("typography", 1, 3),
    "hardcoded-line-height": ("typography", 1, 3),
    "off-token-spacing": ("spacing", 1, 6),
    "off-token-spacing-arg": ("spacing", 1, 6),
    "hardcoded-radius": ("spacing", 1, 3),
    "shadow": ("spacing", 1, 3),
    "glassmorphism": ("color", 2, 4),
    "icon-size": ("touch", 1, 3),
    "emoji-icon": ("states", 3, 3),
}
CATEGORY_POINTS = {
    "hierarchy": 20, "color": 20, "typography": 15,
    "spacing": 15, "touch": 15, "states": 15,
}
STATE_PATTERNS = {
    "empty": re.compile(r"\bEmptyState\b|emptyState|isEmpty\b"),
    "error_retry": re.compile(
        r"\bErrorState\b|errorState|onRetry\b|retry\b", re.I),
    "loading": re.compile(
        r"CircularProgressIndicator|Skeleton|Shimmer|isLoading\b|"
        r"LoadingState\b"),
}


def _icon_buttons_without_tooltip(code):
    count = 0
    for m in re.finditer(r"\bIconButton\s*(?:\.\w+)?\s*\(", code):
        args, _ = lint._balanced_args(code, m.end() - 1)
        if "tooltip" not in args:
            count += 1
    return count


def audit(paths, profile="clean"):
    files = lint.collect(paths)
    texts = {}
    queue = list(files)
    while queue and len(texts) < 500:
        path = queue.pop(0)
        if path in texts:
            continue
        if os.path.getsize(path) > 5_000_000:
            raise ValueError(f"{path}: file too large (>5 MB)")
        with open(path, encoding="utf-8", errors="replace") as f:
            texts[path] = f.read()
        for uri, _p in lint._imports(texts[path]):
            resolved = lint._resolve_import(path, uri)
            if resolved and resolved not in texts \
                    and os.path.isfile(resolved) \
                    and not os.path.islink(resolved):
                queue.append(resolved)
    external = lint.build_external_index(texts)
    findings = []
    for path in files:
        findings.extend(lint.lint_text(texts[path], path, profile,
                                       external))
    by_rule = {}
    for f in findings:
        by_rule[f["rule"]] = by_rule.get(f["rule"], 0) + 1
    deductions = {c: 0 for c in CATEGORY_POINTS}
    detail = {}
    for rule, count in sorted(by_rule.items()):
        if rule not in DEDUCTIONS:
            continue
        category, per, cap = DEDUCTIONS[rule]
        taken = min(per * count, cap)
        detail[rule] = {"count": count, "deduction": taken,
                        "category": category}
        deductions[category] += taken
    # Code-visible facts beyond lint rules.
    def _opted_out(text):
        for line in lint._code_only(text).splitlines()[:5]:
            if lint.IGNORE_FILE_RE.search(line):
                return True
            if line.strip() and not line.strip().startswith("//"):
                break
        return False
    opted_out = [p for p in files if _opted_out(texts[p])]
    joined = "\n".join(texts[p] for p in files
                        if p not in opted_out)
    code = lint._code_only(joined)
    font_sizes = sorted({float(v) for v in
                         re.findall(r"fontSize\s*:\s*(\d+(?:\.\d+)?)",
                                    code)})
    if len(font_sizes) > 5:
        deductions["typography"] += 4
        detail["distinct-font-sizes>5"] = {
            "count": len(font_sizes), "deduction": 4,
            "category": "typography"}
    no_tooltip = _icon_buttons_without_tooltip(code)
    if no_tooltip:
        taken = min(3 * no_tooltip, 6)
        deductions["touch"] += taken
        detail["icon-button-no-tooltip"] = {
            "count": no_tooltip, "deduction": taken,
            "category": "touch"}
    for category in deductions:
        deductions[category] = min(deductions[category],
                                   CATEGORY_POINTS[category])
    ceiling = 100 - sum(deductions.values())
    states_present = {name: bool(pat.search(code))
                      for name, pat in STATE_PATTERNS.items()}
    return {
        "files": len(files),
        "opted_out_files": opted_out,
        "findings": len(findings),
        "findings_by_rule": by_rule,
        "deductions": deductions,
        "deduction_detail": detail,
        "score_ceiling": ceiling,
        "distinct_font_sizes": font_sizes,
        "icon_buttons_without_tooltip": no_tooltip,
        "state_code_present": states_present,
        "not_assessed": [
            "hierarchy/layout quality",
            "actual contrast ratios (needs rendered colors)",
            "touch target sizes in dp (needs layout)",
            "whether empty/error/loading states look right",
            "dark mode rendering",
        ],
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("paths", nargs="+", help="Dart files or directories")
    ap.add_argument("--json", action="store_true", help="JSON output")
    ap.add_argument("--profile", choices=("clean", "expressive"),
                    default=None)
    ap.add_argument("--design-md", metavar="PATH")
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
        result = audit(args.paths, profile)
    except (ValueError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"MECHANICAL AUDIT — {result['files']} file(s), "
              f"{result['findings']} lint finding(s)")
        for category, points in CATEGORY_POINTS.items():
            print(f"  {category}: -{result['deductions'][category]}"
                  f"/{points}")
        for rule, d in result["deduction_detail"].items():
            print(f"    {rule} x{d['count']} -> -{d['deduction']} "
                  f"({d['category']})")
        print(f"score ceiling: {result['score_ceiling']}/100 "
              "(final audit score must not exceed this unless a "
              "finding is dismissed with a reason)")
        if result["opted_out_files"]:
            print("WARNING: opted out via taste-lint ignore-file, "
                  "ceiling does not cover: "
                  + ", ".join(result["opted_out_files"]))
        print(f"state code present: {result['state_code_present']}")
        print("not assessed mechanically: "
              + "; ".join(result["not_assessed"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
