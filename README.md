# Flutter Taste

[![CI](https://github.com/Zaxzz/flutter-taste/actions/workflows/ci.yml/badge.svg)](https://github.com/Zaxzz/flutter-taste/actions/workflows/ci.yml)

**Anti-slop design skills for Flutter. DESIGN.md in, ThemeData out —
and a measured check that it matches your Figma.**

AI coding agents write working Flutter with generic UI: purple-blue
gradients, rainbow avatars, random spacing, three competing buttons.
Flutter Taste is a skill pack that gives your agent actual design
taste for mobile — plus tools to check the result instead of
eyeballing it: a theme generator with a full contrast report, a
scored UI audit, and a Figma verification loop with a bundled
pixel-diff script.

![Flutter Taste before / after](assets/before-after.gif)

![All three examples, before and after](assets/before-after.png)

*Example screens are real Flutter renders from
[`examples/flutter_app/`](examples/flutter_app/) (golden screenshots
regenerated and tolerance-diffed in CI at 99% similarity;
light + dark, 320dp at 2× text); scores are `ui-audit` rubric
estimates, not measurements of a running app. See
[known limitations](docs/KNOWN_LIMITATIONS.md).*

## Install

```sh
npx skills add Zaxzz/flutter-taste@v0.2.1
```

Requires Node.js ≥ 22.20 (the `skills` CLI requirement). If you
forked it, use your own `owner/repo`. Skills are agent instructions
plus scripts your agent will run: review `SKILL.md` and `scripts/`
before installing (`npx skills add Zaxzz/flutter-taste@v0.2.1
--list` previews), keep the install pinned to a release tag, and
commit the generated `skills-lock.json`. Works with Claude Code, Codex, Cursor, Gemini CLI,
OpenCode, and any agent that reads `SKILL.md` skills. Or copy
`skills/*` into your agent's skills directory manually; each skill
is self-contained (scripts and references live inside the skill
folder, because skill installs copy only that folder).

## The five skills

| Skill | What it does |
|---|---|
| [`design-system`](skills/design-system/SKILL.md) | DESIGN.md → tokens, Material 3 ColorScheme, type scale, derived dark theme. One accent, 4pt grid; clean profile by default, declared expressive profile for gradient/glass brands. |
| [`screen-layout`](skills/screen-layout/SKILL.md) | One primary action per screen, safe areas, 48dp touch targets, mandatory empty/loading/error states. |
| [`component-polish`](skills/component-polish/SKILL.md) | Cards, buttons, lists, forms in one consistent dialect — Material 3 *or* Cupertino, never mixed. |
| [`ui-audit`](skills/ui-audit/SKILL.md) | Scores any screen 0–100 across hierarchy, contrast, type, spacing, touch, states — with concrete fixes and a bundled `taste_lint.py` mechanical pass (tracks literals behind variables, functions, and imported cross-file constants), and `audit_score.py`, which caps the score at a deterministic mechanical ceiling. |
| [`figma-verify`](skills/figma-verify/SKILL.md) | Figma → Flutter with a verification loop: generate, render golden (bundled `figma_setup.py` emits the test), pixel-diff + SSIM (incl. foreground similarity a white screen can't inflate), fix, repeat. PNG-export input by default; optional Figma MCP input. |

## Scope: UI only, on purpose

Flutter Taste covers the visual layer: design tokens, layout,
components, motion, accessibility, and Figma fidelity. It does
**not** cover app architecture — state management
(Riverpod/Bloc/etc.), routing, API/data layer, offline sync,
folder structure, or rebuild performance. That is a deliberate
boundary, not an omission: pair it with whatever architecture
guidance your project already uses. The skills assume a theme
exists and screens consume it; how state reaches those screens
is your architecture's job.

## Style profiles and prototype mode

DESIGN.md declares a style profile. **Clean** (default) is flat:
no gradients, no glass, one accent — right for productivity and
business UI. **Expressive** is an explicit opt-in for games,
social, and creative brands: the generator tokenizes the brand
gradient, glass blur, and playful motion
(`AppTokens.brandGradient` / `glassBlurSigma` / `playfulMotion`)
instead of banning them, and the linter stops flagging declared
gradient/glass (`taste_lint.py --design-md DESIGN.md`). Contrast,
touch-target, and state rules apply in both profiles; expressive
text over a gradient must pass AA against the worst stop.

Every skill also has a **quick prototype mode**: ask for a
prototype/MVP/demo and the agent runs a short checklist (tokens,
one primary action, 48dp targets, AA body contrast, no 320dp
overflow) and skips the full state set, dark-mode pass, and
multi-iteration Figma loop — ending with a prototype-debt list
naming what was skipped, so a demo never silently becomes
production.

## The generator (the part advice-only skills don't have)

```sh
python3 tools/design_md_to_theme.py DESIGN.md -o lib/theme/app_theme.dart
```

Reads a human-writable [`DESIGN.md`](examples/DESIGN.md) (brand
colors, type scale, spacing, radius, style profile) and emits Dart design tokens, a
*complete* Material 3 `ColorScheme` (containers, surface containers,
outlines — the roles Flutter otherwise fills with unrelated
fallbacks), `TextTheme`, component themes, and light + dark
`ThemeData`. It prints a contrast report for every text/icon pair
in both modes and warns below WCAG AA. Typos, missing primary,
translucent colors, and out-of-range numbers are errors, not silent
defaults (`--strict` makes a below-AA contrast pair exit 1,
for CI). Zero dependencies, Python 3.10+
(CI matrix: 3.10 and 3.12). The generated theme requires
**Flutter ≥ 3.32** (`CardThemeData` / `DialogThemeData`). On
Windows, `python3` is usually not on PATH — use `python` or the
`py` launcher instead (e.g. `py tools/design_md_to_theme.py ...`);
the same applies to every `python3` command in the skills. The same script is bundled
inside the `design-system` skill so installed skills keep working.

See the generated output: [`examples/app_theme.dart`](examples/app_theme.dart).

## Examples (before / after, audit-scored)

The example app in `examples/flutter_app/` is **test-only**: it has
no platform folders (android/ios/web), so `flutter run` will not
work — `flutter analyze` and `flutter test` are the supported
entry points. See its README.

- [Warung POS](examples/kasir-umkm/README.md) — 41 → 92
- [Student finance tracker](examples/finance-student/README.md) — 47 → 90
- [Laundry order tracking](examples/laundry/README.md) — 52 → 91

## Usage

Install, then just ask your agent:

> "Build a login screen with flutter-taste"
> "Audit this screen with ui-audit"
> "Reproduce this Figma frame and verify it with figma-verify"
> "Quick prototype of a booking flow — prototype mode"

## Optional: Figma MCP input

Measured proof: against a real Figma PNG export, the loop reached
96.98% similarity / 69.54% foreground similarity / grayscale
SSIM 0.9405 in 5 iterations (target 98%, not reached — residual
is text rasterization; foreground is the stricter number). This
proof used the PNG-export path; no MCP read occurred. Full evidence:
[`examples/figma-mcp-test/PROOF.md`](examples/figma-mcp-test/PROOF.md).

`figma-verify` works from a PNG export — free, unlimited, and the
export doubles as the pixel-diff baseline. If you already use
Figma's official MCP server, the skill can instead read the frame
directly (`get_variable_defs`, `get_design_context`,
`get_screenshot`) for exact token values, then run the same local
verification loop. Copy [`.mcp.json.example`](.mcp.json.example)
to `.mcp.json` (remote server only; `.mcp.json` is gitignored —
never commit it or any token), or:

```sh
claude mcp add --transport http figma https://mcp.figma.com/mcp
```

Sign-in is OAuth in the browser; no token goes in the config.
Heads-up on limits (Figma docs, checked 2026-12-20): Starter
plans and View/Collab seats get **20 read-tool calls per month**,
Dev seats 200/day, Full seats 5,000+/day. The skill budgets ≤3
read calls per frame, caches the spec locally, never calls MCP
inside fix iterations, and falls back to the PNG path when limits
or auth get in the way. Details:
[`skills/figma-verify/SKILL.md`](skills/figma-verify/SKILL.md).

## Roadmap

- DESIGN.md import from Figma variables
- Analyzer-grade lint (custom_lint) beyond the grep-grade checker
  (v0.2.1 tracks variables, simple functions/getters, and imported
  cross-file constants; runtime-computed values still need an
  analyzer)
- HCT tonal-palette dark derivation instead of HSL heuristics

## License

Code and docs: MIT — see [LICENSE](LICENSE). Bundled Inter fonts
are © The Inter Project Authors under SIL OFL 1.1 — see
`examples/flutter_app/assets/fonts/Inter-LICENSE.txt`.
