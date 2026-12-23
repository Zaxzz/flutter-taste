# Changelog

All notable changes to Flutter Taste are documented here.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.1] - 2026-12-23

### Added
- `taste_lint.py` cross-file tracking: imported top-level and
  `static const` constants (prefixed imports included), plus
  arrow/single-return functions and getters, same-file and
  cross-file. Linting a single file follows its relative imports
  for definitions. Constants in exempt theme/token files stay
  clean; reassigned or multiply-declared names are dropped.
- `audit_score.py` (tools/ + bundled in ui-audit): deterministic
  mechanical deductions from lint findings plus code-visible
  facts (>5 fontSize literals, IconButtons without tooltip,
  state-code presence), reported as a score ceiling the final
  ui-audit score must not exceed without a stated dismissal.
- CI golden verification: before/after and tagihan screenshots
  are regenerated in CI and tolerance-diffed against the
  committed PNGs at 99% similarity (`figma_diff.py --gate
  similarity`, new option; default both-gate unchanged).
- `CONTRIBUTING.md`, issue templates, PR template.
- Example app uses `flutter_lints` recommended rules (plus the
  pack's stricter extras); the only analyze infos left are the
  known material.dart deprecation notes.

### Changed
- CI hardening: actions pinned to commit SHAs, least-privilege
  `permissions: contents: read`, concurrency cancellation,
  job timeouts, Flutter version pinned, Python matrix 3.10/3.12.
  Tool Python claim is now 3.10+ (what CI proves).

## [0.2.0] - 2026-12-23

### Added
- Expressive style profile: DESIGN.md `## Style` declares
  `profile: clean` (default) or `profile: expressive` with
  optional `gradientFrom`/`gradientTo`. The generator emits
  `AppTokens.styleProfile` / `isExpressive` / `brandGradient` /
  `glassBlurSigma` / `playfulMotion`; gradient colors under the
  clean profile are an error. Skills and `ui-audit` scoring treat
  declared expressive gradient/glass as brand, scored on
  worst-stop contrast and one-gradient-family discipline.
- Quick prototype mode in all five skills: short checklist,
  never-skip list (tokens, primary action, 48dp, AA contrast,
  320dp overflow, semantics), and a prototype-debt list naming
  what was skipped.
- `taste_lint.py` tracks literals hidden behind simple same-file
  variables and alias chains (spacing, font size, radius, color,
  gradient, glass), reporting the definition line; `--profile`
  and `--design-md` make it respect a declared expressive
  profile.
- `figma_setup.py` (tools/ + bundled in figma-verify): generates
  the golden test from the export PNG's real dimensions —
  setUpAll font loading, MaterialIcons, frozen text scale/locale,
  exact physicalSize/DPR; refuses overwrite/symlinks and
  non-divisible DPR.
- figma-verify foreground targets by screen type (image-heavy
  ≥98%, mixed 85–95%, text-heavy gated on structural diffs with
  named glyph-edge noise), chosen before iterating.
- README scope section: UI/visual layer only; architecture,
  state management, routing, and data layer are explicitly out
  of scope.

## [0.1.1] - 2026-12-23

### Fixed
- README install command pinned to the `v0.1.0` release tag; removed
  pre-release wording.
- `examples/figma-mcp-test/PROOF.md` test count corrected to the final
  57/57 Python suite.
- Example-app docs corrected: screenshots use the bundled Inter
  (OFL), not a Roboto alias (Roboto is only a fallback).

### Added
- CI workflow (`.github/workflows/ci.yml`): Python unittest suite plus
  `flutter analyze` / `flutter test` for the example app, with a README
  status badge.
- README notes: generated theme requires Flutter ≥ 3.32; on Windows use
  `python` / `py` instead of `python3`; the example app is test-only
  (no platform folders, `flutter run` unsupported).

## [0.1.0] - 2026-12-23

### Added
- First release. Five design skills for AI coding agents building
  Flutter UI: `design-system`, `screen-layout`, `component-polish`,
  `ui-audit`, `figma-verify`.
- `DESIGN.md` → Material 3 `ThemeData` generator with a WCAG contrast
  report (zero-dependency Python, bundled inside the skill).
- `taste_lint.py` mechanical slop checker.
- Figma verification loop: PNG-export input by default, optional
  official Figma MCP input, bundled pixel-diff + SSIM script.
  Measured against a real Figma export: 96.98% similarity, 69.54%
  foreground similarity, SSIM 0.9405 (target 98%, not reached;
  evidence in `examples/figma-mcp-test/PROOF.md`). MCP input is
  optional and not yet live-tested; see `docs/KNOWN_LIMITATIONS.md`.
- Three before/after example screens with `ui-audit` rubric-estimate
  scores, rendered from the real example Flutter app.
