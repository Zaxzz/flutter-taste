---
name: design-system
description: Build a Flutter design system from a DESIGN.md or brand brief — tokens, Material 3 ColorScheme, typography, spacing, radius, derived dark theme, clean or expressive style profile. Use before writing any screen, or when UI colors/spacing look inconsistent or generic.
---

# Design System (Flutter Taste)

You are setting the visual foundation. Every later screen must consume
these tokens — never hard-code a color, spacing, radius, or font size
in a widget.

## Workflow

1. Look for `DESIGN.md` in the project root. If it exists, run the
   generator bundled with this skill instead of hand-writing a theme
   (path relative to this skill's folder — skill installs copy the
   skill folder only, so never reference repo-level `tools/` or
   `examples/` paths):

   ```sh
   python3 <skill-dir>/scripts/design_md_to_theme.py DESIGN.md \
       -o lib/theme/app_theme.dart
   ```

   Read its contrast report: it checks every text/icon pair in
   light *and* dark. Fix DESIGN.md until no pair is below AA;
   do not ship a theme the generator warned about.
2. If there is no `DESIGN.md`, write one first from the brief using
   `references/DESIGN.example.md` in this skill folder, then
   generate. Show the user the palette before generating screens.
3. Bundle the font. `fontFamily` in DESIGN.md must exist in
   `pubspec.yaml` assets (or be loaded via google_fonts); Flutter
   silently falls back to the platform font otherwise and every
   metric — including Figma comparisons — shifts. Verify the
   weights you use (400/600/700) actually ship.
4. Run `dart format` on the generated file and `flutter analyze`
   on the project. The generator emits code that compiles on
   Flutter ≥ 3.32 (verified), but formatter style follows your
   project's Dart language version, so formatting in-project is
   the last step, not an afterthought.
5. Wire it up: `MaterialApp(theme: AppTheme.light(), darkTheme:
   AppTheme.dark(), themeMode: ThemeMode.system)`.
6. In widgets, read `Theme.of(context).colorScheme` / `.textTheme` and
   `AppTokens.*` for spacing/radius. A literal like `Color(0xFF...)`,
   `EdgeInsets.all(13)`, or `fontSize: 17` outside the theme file is a
   bug — fix it on sight.

## Taste rules (the anti-slop part)

- **One accent color.** Primary + neutrals + at most one accent
  (the generator maps accent to secondary/tertiary; semantic
  success/warning/error are status colors, not decoration, and are
  never used as brand fills). Rainbow palettes and purple-blue
  gradients are the #1 AI-slop tell. No gradient, glassmorphism,
  neumorphism, gradient text, or glow shadow in the default
  **clean** profile — see style profiles below.
- **4pt spacing grid.** Every gap is a token
  (4/8/12/16/24/32/48 via `spaceXs/Sm/Smd/Md/Lg/Xl/Xxl`).
  Random values (13, 18, 22) read as machine-generated.
- **One radius family.** Cards, buttons, inputs share the radius scale
  (e.g. 8/12/16). Don't mix pill buttons with square cards.
- **Flat by default.** Elevation 0 cards with a 1px outline beat
  stacked soft shadows. One shadow level maximum, used sparingly.
- **Type scale with intent.** 5 sizes max (display/headline/title/
  body/label). Body ≥ 14sp, line height 1.4–1.5. Never shrink text to
  fit — cut words instead.
- **Neutrals carry the design.** Background/surface/text are warm or
  cool grays chosen deliberately, not pure `#FFFFFF` on `#000000`.

## Style profiles: clean (default) vs expressive

DESIGN.md declares the profile under `## Style`:

```md
## Style
- profile: clean        # default; flat, no gradient/glass
# or, for brands that genuinely are expressive:
- profile: expressive
- gradientFrom: #7C3AED
- gradientTo: #2563EB
```

- **Clean** fits productivity, business, and SaaS UI. The rules in
  this pack apply as written; the generator emits
  `brandGradient = null`, `glassBlurSigma = 0`.
- **Expressive** is for games, social, and creative brands where
  gradients, glass, hero illustration, or playful motion *are* the
  brand. Declaring it tokenizes those effects
  (`AppTokens.brandGradient`, `glassBlurSigma`, `playfulMotion`)
  instead of banning them — but the discipline stays: one gradient
  family derived from brand colors (never rainbow, never a new
  gradient per screen), text over a gradient must pass AA against
  the *worst* stop, glass only over imagery/gradient (never over
  plain surfaces where it just blurs nothing), playful motion
  still respects reduced-motion settings, and touch/contrast/
  states rules are unchanged. `taste_lint.py --design-md DESIGN.md`
  reads the profile and stops flagging declared gradient/glass.
- Never switch a project to expressive on your own to make a
  screen look richer. If the brief is expressive but DESIGN.md
  says clean, ask — the profile is a brand decision, recorded in
  DESIGN.md, not a per-screen mood.

## Dark mode (derived, not inverted)

- Generate dark from the same tokens (the generator does this):
  background/surface go dark-neutral, primary/accent get *lighter*
  so they stay visible, text becomes off-white — never pure white.
- Check contrast: body text ≥ 4.5:1 (WCAG AA), large text/UI ≥ 3:1,
  in both modes, including onPrimary, error-as-text, and
  onSurfaceVariant. The generator reports all of these; a warning
  is a stop sign, not a suggestion. Status is never color alone —
  pair it with an icon or words (color-blind users).
- Elevation in dark mode = lighter surface, not bigger shadow.

## Semantic colors and states

- success/warning/error come from `AppTokens` (light/dark variants
  generated). Charts use primary + neutrals + at most one accent;
  a rainbow chart palette is slop even when each color is a token.
- Disabled, selected, pressed, and focus states are designed, not
  defaulted: disabled keeps its label readable, focus is visible
  for keyboard/switch users, selected is more than a color change.

## Done when

- `DESIGN.md` exists, `app_theme.dart` is generated from it, and a
  grep for `Color(0x` outside the theme file returns nothing.
- Font bundled and weights verified; contrast report clean in
  light and dark (run the generator with `--strict` so a failing
  pair cannot slip through as a warning); screenshot both modes
  before building screens.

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

Prototype specifics: if there is no DESIGN.md yet, generate one
from a single primary color (defaults fill the rest) instead of
interviewing the user about the palette; note "palette is a
placeholder" in the prototype debt list.
