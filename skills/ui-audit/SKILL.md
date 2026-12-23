---
name: ui-audit
description: Audit an existing Flutter screen or app for design quality — contrast, touch targets, spacing, typography, states, slop tells — and return a 0-100 score with fixable findings. Use to review UI before shipping or to prove a redesign improved it.
---

# UI Audit (Flutter Taste)

Audit what is actually on screen, in **light and dark** — a screen
that only passes in one mode has not passed. Prefer evidence in
this order: running app screenshot/golden > widget code >
description. Say which you used. Never invent findings you cannot
point to. Scores are rubric estimates for ranking fixes, not
measurements: two auditors can differ by a few points, so report
the findings, not just the number.

## Mechanical pass first

Run the bundled linter before scoring by eye (path relative to
this skill's folder):

```sh
python3 <skill-dir>/scripts/taste_lint.py lib/ --strict
python3 <skill-dir>/scripts/audit_score.py lib/
```

`audit_score.py` turns the lint findings into deterministic
rubric deductions and a **score ceiling** (100 − mechanical
deductions, plus code-visible facts: >5 distinct fontSize
literals, IconButtons without tooltip, empty/error/loading code
presence). The final score must not exceed the ceiling unless
you dismiss a finding explicitly with a reason. It does not
assess hierarchy, real contrast ratios, dp target sizes, or dark
rendering — the ceiling is a cap, not a score, and a ceiling of
100 does not mean the screen is good.

It flags hard-coded colors (incl. HSL/HSV/MaterialColor),
`Colors.*`, non-allowlisted `CupertinoColors.*`, fontSize /
fontFamily / letterSpacing / line-height literals, radius
literals, off-token spacing (incl. `EdgeInsetsDirectional`),
gradients, shadows/elevation/blur, icon sizes, and
emoji-as-icons — including literals hidden behind simple
variables and alias chains (`final pad = 13;
EdgeInsets.all(pad)`), arrow/single-return functions and
getters, and imported cross-file top-level / `static const`
constants (`Palette.brand`, prefixed imports included), which
it reports with the definition file and line. Lint the whole
`lib/` tree so cross-file constants resolve; constants defined
in exempt theme/token files stay clean. Pass `--design-md DESIGN.md` (or `--profile expressive`)
so a declared expressive brand is not flagged for its own
gradient/glass tokens; every other rule still applies. It is
grep-grade: findings are review prompts (confirm each in
context), tracking covers single-assignment variables, simple
functions/getters, and imported constants — reassigned or
multiply-declared names are dropped, runtime-computed values
are not tracked — and a clean run does not prove taste — hierarchy and
states still need eyes. Only exact-stem theme/token files are exempt
(`app_theme.dart`, not `checkout_theme.dart`); a file may opt
out with `// taste-lint: ignore-file` in its first five lines
(deliberate before-examples do).

## Scoring rubric (100 points)

Score each category, deduct per finding, floor at 0 per category.

| Category | Points | Deduct for |
|---|---|---|
| Hierarchy & layout | 20 | No clear primary action (−6), competing filled buttons (−4), misaligned edges (−3), card-in-card nesting (−3), decorative hero with no function (−4) |
| Color & contrast | 20 | Body text < 4.5:1 (−8), large text/UI < 3:1 (−4), >1 accent color (−4), undeclared purple-blue gradient / rainbow palette (−4; a declared expressive profile is scored on worst-stop contrast and one-gradient-family discipline instead) |
| Typography | 15 | >5 text sizes (−4), body < 14sp (−4), line height < 1.3 on paragraphs (−3), placeholder used as label (−4) |
| Spacing & rhythm | 15 | Non-4pt values (−1 each, max −6), inconsistent screen padding (−4), groups not separated by space (−5) |
| Touch & accessibility | 15 | Target < 48dp Material / < 44pt Cupertino (−3 each, max −9), icon-only button without semantics/tooltip (−3), color-only status (−3), image/chart without semantics label (−2), invisible focus state (−2) |
| States & robustness | 15 | Missing empty state (−5), missing error+retry (−5), spinner-only loading (−3), overflow at 320dp/2.0× text (−2), dark mode unchecked or broken (−4), emoji-as-icon / placeholder copy shipped (−3) |

**Bands:** 90–100 ship it · 75–89 polish pass · 50–74 redesign the
weak categories · <50 start from `design-system` + `screen-layout`.

## Output format (always this shape)

```
UI AUDIT — <screen/app> — evidence: <screenshot|golden|code>
Score: NN/100 (mechanical ceiling NN/100; Hierarchy NN/20 ·
               Color NN/20 · Type NN/15 · Spacing NN/15 ·
               Touch NN/15 · States NN/15)

Findings (worst first):
1. [category] <what> — <where> — fix: <exact change, token/value>
2. ...

Quick wins (<15 min): <subset of findings>
```

Every finding names the fix concretely ("change `EdgeInsets.all(13)`
to `AppTokens.spaceMd`"), not advice ("improve spacing").

## Before/after proof

When auditing a redesign, audit both versions with this same rubric
and report `before NN → after NN` plus the three findings that moved
the score most. Same rubric, same evidence type, same screen and
data — otherwise the comparison is marketing, not measurement.
Deductions within a category floor at 0; do not double-count one
root cause in two categories (a gradient hero is hierarchy *or*
color, pick the worse).

## Quick prototype mode

When the user asks for a prototype / MVP / demo / "quick" version,
switch to the short checklist instead of running the full process —
and say you did. Prototype mode is a labeled shortcut, not a
lower standard smuggled into production:

- Keep (never skipped): tokens/theme instead of literals, one
  primary action, touch targets ≥48dp, body-text contrast AA,
  no overflow at 320dp, semantics/tooltip on icon-only buttons,
  no fake data presented as real.
- Skip for now: full empty/loading/error/offline state set (ship
  content + the one state the demo actually hits), dark-mode
  screenshot pass, tablet/foldable layout, the full audit rubric,
  and multi-iteration Figma verification (one visual check max).
- End with a **prototype debt** list naming exactly what was
  skipped, so promoting the prototype to production is a
  checklist, not archaeology.

Prototype specifics: audit = mechanical lint pass + the
never-skip list only. Report it as a prototype check with the
debt list, not as a 0–100 production score.
