---
name: component-polish
description: Polish Flutter components — cards, buttons, lists, forms, chips — in consistent Material 3 or Cupertino style. Use when components look generic, mismatched, or AI-generated.
---

# Component Polish (Flutter Taste)

Prerequisite: theme/tokens from `design-system`. Components consume
the theme; they never restyle themselves locally.

## Pick one dialect and stay in it

- **Material 3** (default, cross-platform): `FilledButton`,
  `Card` (elevation 0 + outline), `ListTile`, `NavigationBar`,
  `SearchBar`, `SegmentedButton`.
- **Cupertino** (iOS-first apps): `CupertinoButton`,
  `CupertinoListSection.insetGrouped`, `CupertinoNavigationBar`,
  `CupertinoSlidingSegmentedControl`.
- Mixing dialects on one screen (Material FAB + Cupertino nav bar)
  is an instant slop tell. Platform-adaptive via `.adaptive`
  constructors is fine; visual mixing is not.

## Component rules

**Buttons**
- One filled (primary), rest tonal/outlined/text. Height ≥ 48dp,
  horizontal padding 24dp, label is a verb ("Save", "Add item") —
  never "OK"/"Submit" when a specific verb exists.
- Destructive actions are red *text/outlined*, never filled red
  unless destruction is the screen's purpose. Confirm before delete.

**Cards**
- Elevation 0, 1px `outlineVariant` border, radius from tokens
  (`radiusLg`), internal padding 16dp. Whole card tappable only if
  it navigates; show a chevron or press ripple so it reads tappable.
- A card holds one idea. If it needs its own title + list + footer
  buttons, it's a section — use spacing and a header instead.

**Lists**
- Row: leading icon/avatar 40dp, title `titleMedium`, subtitle
  `bodyMedium` in `onSurfaceVariant`, trailing value/chevron.
  Vertical padding 12dp; separators inset to the text edge.
- Numbers right-align and use tabular figures
  (`FontFeature.tabularFigures()`) so amounts line up.

**Forms**
- Label above the field (not placeholder-as-label), helper/error
  text below, error in words ("Enter a valid phone number").
- One column. Related short fields (city/ZIP) may share a row.
- Validate on submit + on blur, not on every keystroke.

**Chips, badges, avatars**
- Chips for filters/choices only, selected state = filled tonal.
- Badges show counts, capped at "99+". Avatars: initials on a
  token-derived color, never random per-user rainbow.

## Cupertino token mapping (iOS-first apps)

Same DESIGN.md, different dialect tokens: background
`CupertinoColors.systemBackground` / `secondarySystemBackground`,
label `label` / `secondaryLabel`, separator `separator`, accent
from the brand primary (not `systemBlue` by default). Touch
targets follow iOS HIG at 44pt minimum in Cupertino dialect
(48dp stays the Material rule). Type uses the iOS text styles
(`CupertinoTextThemeData`) mapped from the same 5-size scale.
Grouped lists (`CupertinoListSection.insetGrouped`) replace cards;
do not import Material card styling into a Cupertino screen.

## Charts and data viz

- One accent + neutrals; series colors are tokens, never a rainbow
  palette. Categorical series beyond ~5 need direct labels, not
  more hues.
- Label values directly on/near the mark; a legend is a last
  resort. Axis text is `bodyMedium`/`onSurfaceVariant`, gridlines
  `outlineVariant`, no chart border box.
- No pie/donut with more than 5 slices; bars sort by value unless
  time-ordered. Every chart carries a semantics summary of the
  takeaway ("sales up 12% this week"), not "chart".
- Empty/zero data is a designed state, not an axis with nothing.

## Motion

- 200–300ms, `Curves.easeOutCubic` in, `easeIn` out. Animate
  opacity/position/scale of *one* property group, not everything.
- No bounce/elastic on productivity (clean-profile) UI. In a
  declared expressive profile (`AppTokens.playfulMotion`) bounce/
  elastic is allowed on brand moments (reactions, rewards, hero
  entrances) — never on navigation, forms, or destructive flows.
  Respect
  `MediaQuery.disableAnimations` (and `accessibleNavigation`):
  reduced motion means instant state change, not a slower one.
- Page transitions follow the platform; shared-element/hero
  animation only where the same object genuinely continues.
- Choreography: stagger list entrances by ≤30ms per item, cap the
  total at ~300ms, and never animate layout (size/position of
  siblings) when opacity/transform would do.

## Icons, images, copy

- One icon family, one style (outlined *or* filled), sizes from
  20/24dp only, optically aligned with adjacent text. Emoji are
  never icons.
- Images have a fixed aspect ratio, `BoxFit.cover` with a
  deliberate crop, a placeholder color from tokens, and a
  semantics label. No stretched or letterboxed slop.
- Copy: sentence case, verb-first buttons, numbers/dates/currency
  via `intl` formatters for the user's locale — never string
  concatenation like `'Rp${amount}'` without grouping.
- Every interactive component shows pressed/selected/disabled/
  focus states; icon-only buttons carry tooltip + semantics.

## Expressive profile components

Only when DESIGN.md declares `profile: expressive`
(`AppTokens.isExpressive`): gradient fills come from
`AppTokens.brandGradient` (one family, primary actions and hero
surfaces only — not every card), glass surfaces use
`AppTokens.glassBlurSigma` over imagery/gradient with a scrim
that keeps text AA, and larger radius/hero illustration are
brand choices, not per-component improvisation. Clean-profile
projects keep the flat rules above, full stop.

## Done when

- Same component looks identical everywhere it appears (grep for
  one-off `styleFrom` overrides and delete them into the theme).
- Screenshot at light + dark: borders visible, text contrast AA,
  nothing relies on shadow alone to separate surfaces.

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
