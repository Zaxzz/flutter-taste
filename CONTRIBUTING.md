# Contributing to Flutter Taste

Thanks for helping. This is a small skill pack with an honesty
rule: **claims must match evidence**. Most review friction here
is not code style, it is a README sentence that promises more
than a test proves. Keep that in mind and contributions go fast.

## Setup

- Python 3.10+ (tools are zero-dependency)
- Flutter ≥ 3.32 for the example app (CI pins a current stable)
- Node ≥ 22.20 only if you test the `npx skills` install path

## Run the checks

```sh
python3 -m unittest discover -s test -v
cd examples/flutter_app
flutter pub get
flutter analyze --no-fatal-infos
flutter test
```

Golden screenshots are verified in CI by regenerating them and
diffing against the committed PNGs at 99% similarity
(`tools/figma_diff.py --gate similarity`). If your change
intentionally alters a screen, regenerate locally and commit
the new PNGs:

```sh
cd examples/flutter_app
GENERATE_SCREENSHOTS=1 FLUTTER_ROOT=<your flutter> flutter test \
  test/generate_screenshots_test.dart \
  test/tagihan_golden_test.dart --update-goldens
```

## Rules that will get a PR sent back

1. **Bundled copies must stay in sync.** Skill installs copy
   only the skill folder, so scripts live in both `tools/` and
   `skills/<skill>/scripts/`. Edit `tools/`, copy over, and the
   drift tests will tell you if you forgot.
2. **No claim without a check.** New capability = new test, and
   README/KNOWN_LIMITATIONS wording that matches what the test
   actually proves (including what it does not).
3. **Scores are estimates.** ui-audit numbers are rubric
   estimates; never present them, or the Figma similarity
   numbers, as guarantees. Foreground similarity and screen
   type travel with any similarity claim.
4. **Scope is UI only.** State management, routing, and data
   layer guidance belong in a different pack; PRs adding them
   here will be redirected.
5. **No secrets, ever.** No tokens, no personal email, no live
   Figma file links in docs or fixtures. `.mcp.json` stays
   gitignored; MCP example configs are remote-only, token-free.
6. **Expressive is declared, not smuggled.** Gradient/glass
   allowances go through the DESIGN.md style profile, not
   through weakening the clean-profile rules.

## Adding a lint rule or audit deduction

- Rule goes in `tools/taste_lint.py` with a test in `test/`
  (positive case, token-clean case, and the obvious bypass).
- If it should cost audit points, add it to `DEDUCTIONS` in
  `tools/audit_score.py` and to the rubric table in
  `skills/ui-audit/SKILL.md` — same numbers in both places.
- Prefer dropping ambiguous cases over false positives: a
  linter people disable helps nobody.

## Commits and releases

Small, descriptive commits. Update `CHANGELOG.md` under
`[Unreleased]`; releases are tagged `vX.Y.Z` and the README
install command is pinned to the latest tag.
