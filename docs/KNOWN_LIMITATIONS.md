# Known limitations (v0.1)

Honest list, updated by the fifth full audit (2026-12-20), which
installed Flutter 3.50.3 / Dart 3.14.3 and compile-checked
everything. Items are ordered by how much they can mislead a user
if unstated.

## Claims vs evidence

- Example before/after screens are now **real Flutter renders**
  from `examples/flutter_app/` (golden screenshots; the app now
  bundles Inter Regular/Medium/SemiBold/Bold under
  `examples/flutter_app/assets/fonts/`, OFL-licensed). The theme and screens pass `flutter analyze`
  (no errors; one info-level note that
  `package:flutter/material.dart` is deprecated after Flutter
  3.47 in favor of a future `material_ui` package — the generated
  code keeps the classic import for compatibility) and widget
  tests in light + dark and at 320dp with 2× text.
- Example audit scores (41→92 etc.) are still **rubric estimates**
  applied by the pack's author. They rank the redesign; they are
  not measurements of a running app, and another auditor applying
  the same rubric may land a few points away.
- Generated `app_theme.dart` is compile-checked on Flutter
  3.50.3 and format-clean under a Dart ≥3.3 language version;
  projects on the newest language version should run
  `dart format` after generating (formatter style differs).
  `CardThemeData` / `DialogThemeData` require **Flutter ≥ 3.32**;
  on older Flutter, rename those to `CardTheme` / `DialogTheme`.

## Anti-slop coverage

- The skills are instructions, plus a grep-grade linter
  (`taste_lint.py`, bundled with `ui-audit`) for hard-coded
  colors/spacing/font sizes/radius/letter-spacing, gradients,
  shadows/elevation/blur, non-allowlisted Cupertino colors, and
  emoji icons. It cannot see through variables or judge layout;
  it is not an analyzer plugin and nothing forces an agent to
  run it. A clean run does not prove taste.
- Tablet/landscape/foldable and Cupertino token guidance exist
  as rules, not as tested example screens.
- Chart/data-viz guidance covers palette, labeling, and semantics;
  no guidance for maps, media players, camera, or game UI.
- Motion guidance covers durations/easing/reduced-motion and
  basic choreography, not shared-element design.

## Figma 1:1

- `figma_diff.py` reports pixel similarity, foreground similarity,
  and windowed SSIM. SSIM is grayscale 8×8 non-overlapping
  windows — perceptual-ish, not a full Gaussian SSIM.
  Text anti-aliasing and shadow blur differ between Figma and
  Flutter renderers, so a small residual on glyph edges is noise,
  not a layout error. Foreground similarity reduces — but does not
  eliminate — score inflation on sparse screens.
- Foreground is defined against the design image's exact mode
  (most common) color, for both images. On a screen where one
  photo/gradient legitimately covers most pixels, foreground
  shrinks and the number means less — read it with the
  structural diff list, as the skill requires. Scores are
  area-weighted: up to ~2% of pixels (a digit, an icon) can be
  entirely wrong under a PASS. Tolerance Δ≤12 per channel also
  passes a uniform 12-step brand-color shift. Non-default
  tolerance/target runs are flagged in the output.
- The diff script is pure Python: a 720×1600 pair takes ~5s.
  It reads non-interlaced 8-bit PNGs only (what Figma exports and
  Flutter goldens produce), including palette/gray/RGB tRNS alpha
  composited over white (alpha coverage is reported; a
  transparent export over a non-white backdrop can false-pass).
  Inputs are capped (8192px/side, 25 Mpx, 64 MB) so a hostile
  PNG cannot decompress into gigabytes. Interlaced/16-bit files error clearly
  instead of scoring.
- One frame = one state at one size. Dark mode, pressed/disabled,
  empty/error, long-text, RTL, and other device sizes are separate
  verifications; the skill requires listing what was not verified.
- Effects with no exact Flutter equivalent (background blur, blend
  modes, inner shadows, complex masks) can only be approximated
  and must be reported as known deltas.
- Figma MCP support is **optional input guidance, not a tested
  integration**: the `figma-verify` skill documents the official
  remote (`https://mcp.figma.com/mcp`) and desktop
  (`http://127.0.0.1:3845/mcp`) servers, call budgeting, and PNG
  fallback, and ships example MCP configs. It was not live-tested
  against a Figma account (no credentials available when added,
  2026-12-20) — only config validity, endpoint reachability
  (401 without OAuth, as expected), and the existing test suite.
  Rate limits quoted are from Figma's docs on that date and may
  change; per Figma staff guidance they follow the plan/seat
  owning the file, not the reader's best seat. Both servers
  expose write tools that can edit design files or spend AI
  credits (desktop included, via Code Connect writes) — the
  skill forbids calling them and prescribes an allowlist, but
  enforcement is the client's tool-approval settings, not
  this pack. The PNG-export path remains the primary, fully local
  route; no Figma REST API integration ships in this pack.

## Generator

- Dark theme is derived by lightness/saturation heuristics, not a
  perceptual color system (no HCT/tonal palettes). Brand colors can
  shift hue family in dark mode; always eyeball the dark screenshot.
- Contrast report covers 34 generated-role pairs (light + dark).
  Colors an app adds itself (chart series, image overlays, brand
  gradients) are not checked.
- `fontFamily` must be bundled by the app; the generator cannot
  verify pubspec assets and warns in the generated file header.
- Spacing tokens assume the DESIGN.md grid unit; a base other than
  4 produces tokens that no longer match the skills' 4pt examples.
