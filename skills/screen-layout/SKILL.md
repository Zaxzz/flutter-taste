---
name: screen-layout
description: Lay out a Flutter screen with clear hierarchy — one primary action, safe areas, 48dp touch targets, and mandatory empty/loading/error states. Use when building or restructuring any screen.
---

# Screen Layout (Flutter Taste)

Prerequisite: tokens/theme from the `design-system` skill. If the
project has no theme yet, run that skill first.

## Hierarchy rules

- **One primary action per screen.** Exactly one filled button (or FAB)
  that answers "what is this screen for?". Everything else is tonal,
  outlined, or text. Two filled buttons = no hierarchy.
- **Reading order:** title → key number/content → primary action →
  secondary detail. Put the most important value highest and largest;
  don't bury it under decorative headers.
- **Group by proximity.** Related items 8dp apart, groups 24–32dp
  apart, screen edge padding 16–20dp. Whitespace is the divider;
  reach for `Divider` only when groups would otherwise blur.
- **Align to one left edge.** Titles, cards, and list rows share the
  same inset. Centered text is for empty states and dialogs only.

## Mobile mechanics (non-negotiable)

- Wrap body in `SafeArea`; respect `MediaQuery.padding` for notches
  and gesture bars. Bottom actions sit above the home indicator.
- **Touch targets ≥ 48×48dp** (`AppTokens.minTouchTarget`), including
  icon buttons — use `IconButton` padding, not bare `GestureDetector`
  on a 24dp icon.
- Lists that can grow use `ListView.builder`, never a `Column` of
  children inside a scroll view. Long text truncates with ellipsis
  and a tooltip/semantics label, never overflows.
- Keyboard: forms scroll (`SingleChildScrollView` + `resizeToAvoid-
  BottomInset`), the primary action stays reachable, fields use the
  right `keyboardType` and `textInputAction` chain.
- Test at 320dp width and 1.3× **and 2.0×** text scale. If it
  overflows or clips there, it isn't done. Long words and other
  locales (Indonesian/German strings run long) must wrap or
  truncate with semantics, never overflow.
- Responsive: cap content width (~600dp) on tablet/landscape
  instead of stretching phone layouts edge to edge; navigation
  may become a rail. RTL: use `EdgeInsetsDirectional` /
  `AlignmentDirectional` so layouts mirror correctly.

## Tablet, landscape, foldables

- Breakpoints: <600dp phone (bottom nav), 600–839dp rail +
  capped content, ≥840dp rail + two-pane where the content has a
  list/detail shape (list left 320–400dp, detail right). A phone
  layout stretched to 1200dp is slop at a larger size.
- Content max width ~600dp for reading/forms; grids add columns
  instead of growing cards.
- Foldables: respect `MediaQuery.displayFeatures` hinge bounds —
  never put a primary action or text across the hinge; two-pane
  splits at the hinge when present.
- Landscape phones are short, not wide tablets: keep the primary
  action reachable without scrolling past a hero.

## States are part of the screen

Every data screen ships four states, designed — not afterthoughts:

1. **Loading:** skeleton/shimmer matching the final layout, not a
   lone spinner in the center (spinner only for <300ms actions).
2. **Empty:** icon + one-line explanation + the action that fills it
   ("No transactions yet — Add your first one"). Never a blank page.
3. **Error:** what happened in plain words + Retry. Never a raw
   exception string.
4. **Content:** the happy path.
5. **Offline / permission-denied / partial:** cached data with a
   plain-words notice, a permission explanation with a settings
   path, pagination loading at the list end. Success feedback
   (snackbar with Undo for destructive actions) is a state too.

## Anti-slop checks before you call it done

- No hero gradient banner in the clean profile; in a declared
  expressive profile (`AppTokens.isExpressive`) a hero is allowed
  if it carries the primary action or key content, not decoration
  pushing content below the fold.
- No card-in-card-in-card nesting; one surface level per group.
- Icons from one family (Material Symbols *or* Cupertino), one weight.
- If removing an element changes nothing, remove it.

- No emoji as icons, no stock-illustration hero, no fake chart or
  placeholder data shipped as content. Copy is sentence case,
  specific, and free of exclamation marks.
- Semantics: images/charts carry a label describing the takeaway;
  reading order matches visual order; decorative elements are
  excluded from semantics.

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

Prototype specifics: content state first, one primary action,
320dp check. Empty/error states go on the debt list unless the
demo flow hits them.
