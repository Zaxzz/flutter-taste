# Proof — figma-verify loop vs a real Figma export (2026-12-20)

## Baseline (real, not simulated)

- `figma-export.png` in this folder is a **real PNG export from Figma**
  (720×1600, frame 360×800 @2x), exported 2026-12-20 ~20:04 WIB from
  the live file in the user's account:
  (live Figma file link withheld from the public repo; frame "Tagihan Kos", 360x800)
  frame "Tagihan Kos": title, Rp850.000, "Jatuh tempo 25 Desember",
  rows Sewa kamar Rp650.000 / Listrik Rp120.000 / WiFi Rp80.000,
  teal "Bayar Sekarang" button.
- Build side: `flutter.png`, a real Flutter golden render (720×1600)
  of `examples/flutter_app/lib/tagihan_screen.dart`, re-rendered after
  every iteration (`flutter test --update-goldens`, GENERATE_SCREENSHOTS=1).
- Diff tool: `tools/figma_diff.py` (tolerance 12/channel, target 98%).

Measured from the export itself: white background, ink #171717,
secondary #525252, hairline #E5E5E5, teal #0F766E; dividers at
y 220/276/332dp, button y 716–771.5dp, x 24–336dp.

## Iterations

| # | Change | Similarity | Foreground | SSIM |
|---|--------|-----------:|-----------:|-----:|
| 0 | Screen as built from the earlier spec (extra eyebrow/label/pill/reminder the real frame doesn't have, off-white bg) | 91.53% | 38.36% | 0.8558 |
| 1 | Match real frame: remove extra elements, white bg, measured colors, bold title/amount, plain subtitle, hairline rows, 56dp button | 94.44% | 52.97% | 0.8858 |
| 2 | Font sizes from measured text widths (title 23, amount 46, subtitle/rows 16), spacing | 95.93% | 61.71% | 0.9075 |
| 3 | Vertical alignment to measured glyph bands, amount 47, subtitle 15.5 | 96.42% | 65.44% | 0.9218 |
| 4 | Bundle real Inter (Regular/Medium/SemiBold/Bold, OFL) in the example app instead of the Roboto alias; Inter sizes (21.5/41.5/15/15) | 96.32% | 64.27% | 0.9174 |
| 5 | Re-align bands under Inter (spacers, amount 42, subtitle 14.6) | **96.98%** | **69.54%** | **0.9405** |

Final: **96.98% similarity, 69.54% foreground similarity, SSIM 0.9405**
(34,813 / 1,152,000 differing pixels). Above 90%, **below the 98%
target** — reported as-is, not rounded up.

## Remaining diffs (honest)

- Text rasterization: Figma's renderer vs Flutter/Skia anti-aliasing
  and hinting differ per glyph edge; this is the bulk of the residual
  ~3% and cannot be tuned away with layout.
- Exact font size/weight of the Figma frame is unknown (no MCP/API
  read of the file — see REPORT.md on the OAuth wall), so sizes were
  fitted from measured glyph widths/heights, landing within ~1–2dp
  of the export's element bands.
- Foreground similarity (69.54%) is the stricter number: it ignores
  the shared white background, so glyph-edge differences weigh more.

## Checks

- `flutter analyze`: no errors/warnings (info-level deprecation notes
  for `package:flutter/material.dart` on Flutter 3.50.3 only).
- Widget/golden tests: 10/10 pass; before/after example screenshots
  regenerated with the bundled Inter.
- Python suite: 84/84 pass at v0.2.1 (57/57 at v0.1.0; 43 at proof time).
- `taste_lint.py` on `tagihan_screen.dart`: **31 findings** at v0.2.1 (23 at v0.1.0, 16 before the fifth-audit lint expansion; variable tracking now also flags the spec colors at their use sites) — the
  screen is deliberately spec-literal (hardcoded colors/sizes fitted
  to the frame). A production version should route these through the
  generated theme tokens; the lint result is recorded, not hidden.
