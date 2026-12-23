# Changelog

All notable changes to Flutter Taste are documented here.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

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
