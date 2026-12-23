#!/usr/bin/env python3
"""DESIGN.md -> Flutter ThemeData generator (Flutter Taste).

Reads a small, human-writable DESIGN.md and emits a Dart file with
design tokens, a *complete* Material 3 ColorScheme (containers,
surface containers, outlines — not just the required roles, whose
unspecified values fall back to unrelated colors in Flutter),
TextTheme, component themes, and ThemeData (light + dark).
No dependencies. Python 3.10+.

DESIGN.md format (only Colors/primary is required):

    # Brand Name

    ## Colors
    - primary: #0F766E
    - accent: #F59E0B        (optional; defaults to primary)
    - background: #FAFAF9    (optional)
    - surface: #FFFFFF       (optional)
    - text: #1C1917          (optional)
    - error: #DC2626         (optional)
    - success: #15803D       (optional)
    - warning: #B45309       (optional)

    ## Typography
    - fontFamily: Inter
    - display: 32
    - headline: 24
    - title: 18
    - body: 15
    - label: 13

    ## Spacing
    - base: 4                (grid unit; 4 recommended)

    ## Radius
    - small: 8
    - medium: 12
    - large: 16

    ## Style
    - profile: clean          (clean | expressive; default clean)
    - gradientFrom: #7C3AED   (expressive only; defaults to primary)
    - gradientTo: #2563EB     (expressive only; defaults to accent)

The clean profile (default) is flat: no brand gradient token, no
glass blur. The expressive profile is an explicit opt-in for brands
that genuinely use gradients / glass / playful motion (games,
social, creative brands): it emits AppTokens.brandGradient,
glassBlurSigma and playfulMotion so those effects are tokenized
instead of improvised per widget. Declaring gradient colors under
the clean profile is an error, not a silent override.

Keys are case-insensitive; `**bold**` keys, trailing comments
(`#112233 // brand`) and unit suffixes (`15px`, `8dp`, `13sp`) are
accepted. Unknown keys, out-of-range numbers, translucent colors and
a missing primary are errors — silently falling back to defaults is
how a typo (`primari:`) ships the wrong brand color.

Usage:
    python3 design_md_to_theme.py DESIGN.md -o lib/theme/app_theme.dart
    python3 design_md_to_theme.py DESIGN.md          # prints to stdout
"""
import argparse
import colorsys
import os
import re
import sys

DEFAULTS = {
    "colors": {
        "background": "#FAFAF9",
        "surface": "#FFFFFF",
        "text": "#1C1917",
        "error": "#DC2626",
        "success": "#15803D",
        "warning": "#B45309",
    },
    "typography": {
        "fontFamily": "Inter",
        "display": "32",
        "headline": "24",
        "title": "18",
        "body": "15",
        "label": "13",
    },
    "spacing": {"base": "4"},
    "radius": {"small": "8", "medium": "12", "large": "16"},
    "style": {"profile": "clean"},
}
KNOWN_KEYS = {
    "colors": {"primary", "accent", "background", "surface", "text",
               "error", "success", "warning"},
    "typography": {"fontfamily", "display", "headline", "title",
                   "body", "label"},
    "spacing": {"base"},
    "radius": {"small", "medium", "large"},
    "style": {"profile", "gradientfrom", "gradientto"},
}
CANONICAL = {"fontfamily": "fontFamily",
             "gradientfrom": "gradientFrom",
             "gradientto": "gradientTo"}

HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
KV_RE = re.compile(r"^\s*[-*]?\s*\*{0,2}([A-Za-z][\w ]*?)\*{0,2}\s*[:=]\s*(.+?)\s*$")
SECTION_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
FONT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _-]*$")
NUMBER_RE = re.compile(r"^(-?\d+(?:\.\d+)?)\s*(?:px|dp|sp)?$", re.I)


def _strip_comment(value):
    value = value.strip().strip("`").strip()
    value = re.split(r"\s+//", value)[0]
    value = re.split(r"\s+#(?![0-9a-fA-F]{6}\b)", value)[0]
    value = value.strip().strip("`").strip()
    if value.startswith("**") and value.endswith("**") and len(value) > 4:
        value = value[2:-2].strip()
    return value


def _number(section, key, raw, lo, hi):
    m = NUMBER_RE.match(raw.strip())
    if not m:
        raise ValueError(
            f"{section}/{key} is not a number: {raw!r} "
            f"(write e.g. '{key}: 16' or '{key}: 16px')")
    val = float(m.group(1))
    if not (lo <= val <= hi):
        raise ValueError(
            f"{section}/{key}={val:g} is outside the sane range "
            f"{lo:g}..{hi:g} — fix DESIGN.md instead of shipping it")
    return val


def parse_design_md(text):
    """Parse DESIGN.md into (brand, {section: {key: value}}).

    Raises ValueError with a human-readable message on any problem.
    """
    data = {s: dict(v) for s, v in DEFAULTS.items()}
    section = None
    brand = "App"
    seen_primary = False
    seen_keys = set()
    in_fence = False
    for lineno, line in enumerate(text.lstrip("\ufeff").splitlines(), 1):
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = SECTION_RE.match(line)
        if m:
            name = m.group(2).strip()
            # Tolerate "## Colors:" and "## 🎨 Colors": compare on
            # letters only, so a decorated heading still matches.
            low = re.sub(r"[^a-z]", "", name.lower())
            if len(m.group(1)) == 1 and section is None and brand == "App":
                # Brand goes into a // comment; keep unicode letters,
                # strip anything that could break out of the line.
                brand = re.sub(r"[^\w .\-]", "", name,
                               flags=re.UNICODE).strip()[:80] or "App"
                section = None
            elif low in data:
                section = low
            else:
                section = None
            continue
        if not section or not line.strip():
            continue
        kv = KV_RE.match(line)
        if not kv:
            continue
        key = kv.group(1).strip().lower()
        if key == "font family":
            key = "fontfamily"
        key = key.replace(" ", "") if section == "style" else key
        if key not in KNOWN_KEYS[section]:
            raise ValueError(
                f"line {lineno}: unknown key '{kv.group(1).strip()}' in "
                f"## {section.title()} (known: "
                f"{', '.join(sorted(KNOWN_KEYS[section]))}). "
                f"Refusing to guess — a typo here would silently "
                f"ship default colors.")
        if (section, key) in seen_keys:
            raise ValueError(
                f"line {lineno}: duplicate key '{kv.group(1).strip()}' "
                f"in ## {section.title()} — last-wins would silently "
                "ship whichever value came second; keep one.")
        seen_keys.add((section, key))
        value = _strip_comment(kv.group(2))
        data[section][CANONICAL.get(key, key)] = value
        if section == "colors" and key == "primary":
            seen_primary = True
    if not seen_primary:
        raise ValueError(
            "DESIGN.md has no 'primary' color under ## Colors. "
            "It is the one required value; everything else has a "
            "default. Refusing to invent a brand color.")
    if "accent" not in data["colors"]:
        data["colors"]["accent"] = data["colors"]["primary"]
    for key, val in data["colors"].items():
        if not HEX_RE.match(val):
            raise ValueError(
                f"color '{key}' is not a 6-digit hex color: {val!r} "
                f"(write e.g. '{key}: #0F766E'; alpha/translucent "
                f"colors are not supported because contrast math "
                f"would be wrong)")
    font = data["typography"]["fontFamily"]
    if not FONT_RE.match(font):
        raise ValueError(
            f"fontFamily {font!r} contains characters that cannot go "
            f"into generated Dart safely; use a plain family name "
            f"like 'Inter' or 'Plus Jakarta Sans'")
    t = data["typography"]
    for key, lo, hi in [("display", 20, 64), ("headline", 16, 48),
                        ("title", 14, 32), ("body", 12, 24),
                        ("label", 10, 20)]:
        t[key] = f"{_number('typography', key, t[key], lo, hi):g}"
    sizes = [float(t[k]) for k in
             ("display", "headline", "title", "body", "label")]
    if sizes != sorted(sizes, reverse=True):
        raise ValueError(
            "typography sizes must descend display >= headline >= "
            f"title >= body >= label, got {sizes}")
    if float(t["body"]) < 14:
        raise ValueError(
            f"typography/body={t['body']} is below 14sp — body text "
            "that small fails readability; cut words, not font size")
    base = _number("spacing", "base", data["spacing"]["base"], 2, 8)
    data["spacing"]["base"] = f"{base:g}"
    r = data["radius"]
    for key in ("small", "medium", "large"):
        r[key] = f"{_number('radius', key, r[key], 0, 32):g}"
    radii = [float(r[k]) for k in ("small", "medium", "large")]
    if radii != sorted(radii):
        raise ValueError(
            f"radius must ascend small <= medium <= large, got {radii}")
    style = data["style"]
    profile = style["profile"].strip().lower()
    if profile not in ("clean", "expressive"):
        raise ValueError(
            f"style/profile must be 'clean' or 'expressive', "
            f"got {style['profile']!r}")
    style["profile"] = profile
    for key in ("gradientFrom", "gradientTo"):
        if key in style and not HEX_RE.match(style[key]):
            raise ValueError(
                f"style/{key} is not a 6-digit hex color: "
                f"{style[key]!r}")
    if profile == "clean" and any(
            k in style for k in ("gradientFrom", "gradientTo")):
        raise ValueError(
            "style/gradientFrom|gradientTo declared under the clean "
            "profile — set 'profile: expressive' if this brand "
            "really uses gradients, or remove the gradient colors")
    if profile == "expressive":
        style.setdefault("gradientFrom", data["colors"]["primary"])
        style.setdefault("gradientTo", data["colors"]["accent"])
    return brand, data


def dart_color(hex_value):
    return f"Color(0xFF{hex_value.lstrip('#').upper()})"


def _rgb(hex_value):
    h = hex_value.lstrip("#")[-6:]
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _hex(rgb):
    return "#" + "".join(
        f"{round(max(0.0, min(1.0, c)) * 255):02X}" for c in rgb)


def blend(a, b, t):
    """t=0 -> a, t=1 -> b, in sRGB space (good enough for tints)."""
    ra, rb = _rgb(a), _rgb(b)
    return _hex(tuple(x + (y - x) * t for x, y in zip(ra, rb)))


def darken(hex_value, target_lightness=0.10):
    r, g, b = _rgb(hex_value)
    h, _l, s = colorsys.rgb_to_hls(r, g, b)
    return _hex(colorsys.hls_to_rgb(h, target_lightness, min(s, 0.25)))


def lighten_for_dark(hex_value, floor=0.55):
    """Lift brand colors for dark surfaces, but cap the lift:
    forcing L=0.62 turned a deep teal into neon cyan."""
    r, g, b = _rgb(hex_value)
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    l = min(max(l, floor), 0.72)
    return _hex(colorsys.hls_to_rgb(h, l, min(s * 0.8, 0.65)))


def luminance(hex_value):
    def chan(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (chan(c) for c in _rgb(hex_value))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def on_color(bg):
    return "#FFFFFF" if contrast(bg, "#FFFFFF") >= contrast(bg, "#000000") \
        else "#000000"


def _on_container(container, text):
    return text if contrast(container, text) >= 4.5 else on_color(container)


def scheme_colors(data, dark):
    """Full role set for one brightness. Every role the skills and
    examples reference is emitted explicitly."""
    c = data["colors"]
    if dark:
        bg = darken(c["background"], 0.06)
        surface = darken(c["surface"], 0.10)
        text = "#F5F5F4"
        primary = lighten_for_dark(c["primary"])
        accent = lighten_for_dark(c["accent"])
        error = lighten_for_dark(c["error"], floor=0.64)
        success = lighten_for_dark(c["success"])
        warning = lighten_for_dark(c["warning"])
        container_t = 0.72
        variant_t = 0.38
    else:
        bg, surface, text = c["background"], c["surface"], c["text"]
        primary, accent, error = c["primary"], c["accent"], c["error"]
        success, warning = c["success"], c["warning"]
        container_t = 0.86
        variant_t = 0.34
    roles = {
        "primary": primary,
        "onPrimary": on_color(primary),
        "primaryContainer": blend(primary, surface, container_t),
        "secondary": accent,
        "onSecondary": on_color(accent),
        "secondaryContainer": blend(accent, surface, container_t),
        "tertiary": accent,
        "onTertiary": on_color(accent),
        "tertiaryContainer": blend(accent, surface, container_t),
        "error": error,
        "onError": on_color(error),
        "errorContainer": blend(error, surface, container_t),
        "surface": surface,
        "onSurface": text,
        "onSurfaceVariant": blend(text, bg, variant_t),
        "outline": blend(text, bg, 0.50),
        "outlineVariant": blend(text, bg, 0.82),
        "inverseSurface": text,
        "onInverseSurface": bg,
        "inversePrimary": lighten_for_dark(primary) if not dark else c["primary"],
        "shadow": "#000000",
        "scrim": "#000000",
        "surfaceTint": primary,
    }
    roles["onPrimaryContainer"] = _on_container(roles["primaryContainer"], text)
    roles["onSecondaryContainer"] = _on_container(roles["secondaryContainer"], text)
    roles["onTertiaryContainer"] = roles["onSecondaryContainer"]
    roles["onErrorContainer"] = _on_container(roles["errorContainer"], text)
    roles["surfaceContainerLowest"] = bg
    roles["surfaceContainerLow"] = blend(bg, surface, 0.35)
    roles["surfaceContainer"] = blend(bg, surface, 0.55)
    roles["surfaceContainerHigh"] = blend(bg, surface, 0.75)
    roles["surfaceContainerHighest"] = blend(bg, surface, 0.9)
    # Fixed roles: same in light and dark by definition, so derive
    # from the light brand colors in both modes. Without these,
    # Flutter falls back to container colors and fixed-role widgets
    # silently change with brightness.
    fixed_src = {"primary": c["primary"], "secondary": c["accent"],
                 "tertiary": c["accent"]}
    for name, src in fixed_src.items():
        fixed = blend(src, "#FFFFFF", 0.82)
        roles[name + "Fixed"] = fixed
        roles[name + "FixedDim"] = blend(src, "#FFFFFF", 0.62)
        roles["on" + name.capitalize() + "Fixed"] = _on_container(fixed, "#1C1917")
        roles["on" + name.capitalize() + "FixedVariant"] = blend(
            roles["on" + name.capitalize() + "Fixed"], fixed, 0.30)
    roles["surfaceDim"] = blend(bg, text, 0.06) if not dark else bg
    roles["surfaceBright"] = surface if not dark else blend(surface, text, 0.10)
    roles["_success"] = success
    roles["_warning"] = warning
    return roles


def contrast_report(data):
    """(label, ratio, minimum) for every pair that carries text/icons,
    in both brightnesses — not just light text/background."""
    pairs = []
    for dark in (False, True):
        mode = "dark" if dark else "light"
        r = scheme_colors(data, dark)
        checks = [
            ("text/background", r["onSurface"], r["surfaceContainerLowest"], 4.5),
            ("text/surface", r["onSurface"], r["surface"], 4.5),
            ("variant text/surface", r["onSurfaceVariant"], r["surface"], 4.5),
            ("onPrimary/primary", r["onPrimary"], r["primary"], 4.5),
            ("primary as text/surface", r["primary"], r["surface"], 4.5),
            ("onSecondary/secondary", r["onSecondary"], r["secondary"], 4.5),
            ("onError/error", r["onError"], r["error"], 4.5),
            ("error as text/surface", r["error"], r["surface"], 4.5),
            ("success as text/surface", r["_success"], r["surface"], 4.5),
            ("warning as text/surface", r["_warning"], r["surface"], 4.5),
            ("outline/surface (UI)", r["outline"], r["surface"], 3.0),
            ("variant text/background", r["onSurfaceVariant"],
             r["surfaceContainerLowest"], 4.5),
            ("onPrimaryContainer/primaryContainer",
             r["onPrimaryContainer"], r["primaryContainer"], 4.5),
            ("onSecondaryContainer/secondaryContainer",
             r["onSecondaryContainer"], r["secondaryContainer"], 4.5),
            ("onErrorContainer/errorContainer",
             r["onErrorContainer"], r["errorContainer"], 4.5),
            ("onInverseSurface/inverseSurface",
             r["onInverseSurface"], r["inverseSurface"], 4.5),
            ("inversePrimary/inverseSurface",
             r["inversePrimary"], r["inverseSurface"], 4.5),
        ]
        for label, fg, bg, minimum in checks:
            pairs.append((f"{mode} {label}", contrast(fg, bg), minimum))
    return pairs


def generate(brand, data):
    t, s, r = data["typography"], data["spacing"], data["radius"]
    style = data.get("style", {"profile": "clean"})
    expressive = style.get("profile") == "expressive"
    if expressive:
        gradient_dart = (
            "LinearGradient(\n"
            "      begin: Alignment.topLeft,\n"
            "      end: Alignment.bottomRight,\n"
            f"      colors: [{dart_color(style['gradientFrom'])}, "
            f"{dart_color(style['gradientTo'])}])")
    else:
        gradient_dart = "null"
    base = float(s["base"])
    light = scheme_colors(data, False)
    dark = scheme_colors(data, True)

    def scheme(roles, brightness):
        lines = [f"        brightness: {brightness},"]
        for key, val in roles.items():
            if key.startswith("_"):
                continue
            lines.append(f"        {key}: {dart_color(val)},")
        return "\n".join(lines)

    return f"""// GENERATED by flutter-taste design_md_to_theme.py from DESIGN.md.
// Brand: {brand}. Regenerate instead of editing by hand.
// NOTE: fontFamily '{t['fontFamily']}' must be bundled in pubspec.yaml
// (or loaded via google_fonts) — Flutter silently falls back to the
// platform font if it is missing, and every metric shifts.
// Requires Flutter >= 3.32 (CardThemeData/DialogThemeData).
// Style profile: {'expressive' if expressive else 'clean'} (declared in DESIGN.md ## Style).
import 'package:flutter/material.dart';

/// Design tokens — the single source of truth for spacing and radius.
/// Rule: never hard-code a spacing/radius value in a widget; use these.
abstract final class AppTokens {{
  static const double spaceUnit = {base:g};
  static const double spaceXs = spaceUnit * 1; // {base * 1:g}
  static const double spaceSm = spaceUnit * 2; // {base * 2:g}
  static const double spaceSmd = spaceUnit * 3; // {base * 3:g}
  static const double spaceMd = spaceUnit * 4; // {base * 4:g}
  static const double spaceLg = spaceUnit * 6; // {base * 6:g}
  static const double spaceXl = spaceUnit * 8; // {base * 8:g}
  static const double spaceXxl = spaceUnit * 12; // {base * 12:g}
  static const double radiusSm = {float(r['small']):g};
  static const double radiusMd = {float(r['medium']):g};
  static const double radiusLg = {float(r['large']):g};
  static const double radiusFull = 999; // pills / fully rounded
  static const double minTouchTarget = 48;
  static const double letterSpacingEyebrow = 1.2;
  static const Color success = {dart_color(light['_success'])};
  static const Color warning = {dart_color(light['_warning'])};
  static const Color successDark = {dart_color(dark['_success'])};
  static const Color warningDark = {dart_color(dark['_warning'])};
  // Style profile from DESIGN.md. Clean (default): flat, no brand
  // gradient, no glass. Expressive is a declared opt-in — use these
  // tokens for gradient/glass/playful motion instead of inventing
  // per-widget values, and check text contrast against the worst
  // gradient stop.
  static const String styleProfile = '{style.get("profile", "clean")}';
  static const bool isExpressive = {str(expressive).lower()};
  static const LinearGradient? brandGradient = {gradient_dart};
  static const double glassBlurSigma = {16 if expressive else 0};
  static const bool playfulMotion = {str(expressive).lower()};
}}

abstract final class AppTheme {{
  static const String fontFamily = '{t['fontFamily']}';

  // Five sizes, mapped onto every TextTheme slot so reaching for
  // bodyLarge/titleSmall cannot smuggle in a sixth size or a
  // default color.
  static TextTheme _textTheme(Color color) {{
    TextStyle style(double size, FontWeight weight, double height) => TextStyle(
        fontSize: size, fontWeight: weight, height: height, color: color);
    return TextTheme(
      displayLarge: style({float(t['display']):g}, FontWeight.w700, 1.15),
      displayMedium: style({float(t['display']):g}, FontWeight.w700, 1.15),
      displaySmall: style({float(t['display']):g}, FontWeight.w700, 1.15),
      headlineLarge: style({float(t['headline']):g}, FontWeight.w600, 1.25),
      headlineMedium: style({float(t['headline']):g}, FontWeight.w600, 1.25),
      headlineSmall: style({float(t['headline']):g}, FontWeight.w600, 1.25),
      titleLarge: style({float(t['title']):g}, FontWeight.w600, 1.3),
      titleMedium: style({float(t['title']):g}, FontWeight.w600, 1.3),
      titleSmall: style({float(t['title']):g}, FontWeight.w600, 1.3),
      bodyLarge: style({float(t['body']):g}, FontWeight.w400, 1.45),
      bodyMedium: style({float(t['body']):g}, FontWeight.w400, 1.45),
      bodySmall: style({float(t['body']):g}, FontWeight.w400, 1.45),
      labelLarge: style({float(t['label']):g}, FontWeight.w600, 1.3),
      labelMedium: style({float(t['label']):g}, FontWeight.w600, 1.3),
      labelSmall: style({float(t['label']):g}, FontWeight.w600, 1.3),
    );
  }}

  static ThemeData _base(ColorScheme scheme) {{
    final radiusMd = BorderRadius.circular(AppTokens.radiusMd);
    final buttonShape = RoundedRectangleBorder(borderRadius: radiusMd);
    const minSize = Size(0, AppTokens.minTouchTarget);
    return ThemeData(
      useMaterial3: true,
      colorScheme: scheme,
      fontFamily: fontFamily,
      scaffoldBackgroundColor: scheme.surfaceContainerLowest,
      textTheme: _textTheme(scheme.onSurface),
      appBarTheme: AppBarTheme(
        backgroundColor: scheme.surfaceContainerLowest,
        foregroundColor: scheme.onSurface,
        elevation: 0,
        scrolledUnderElevation: 0,
      ),
      cardTheme: CardThemeData(
        elevation: 0,
        color: scheme.surface,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(AppTokens.radiusLg),
          side: BorderSide(color: scheme.outlineVariant),
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(minimumSize: minSize, shape: buttonShape),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style:
            OutlinedButton.styleFrom(minimumSize: minSize, shape: buttonShape),
      ),
      textButtonTheme: TextButtonThemeData(
        style: TextButton.styleFrom(minimumSize: minSize, shape: buttonShape),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: scheme.surface,
        border: OutlineInputBorder(
            borderRadius: radiusMd,
            borderSide: BorderSide(color: scheme.outline)),
        enabledBorder: OutlineInputBorder(
            borderRadius: radiusMd,
            borderSide: BorderSide(color: scheme.outline)),
        focusedBorder: OutlineInputBorder(
            borderRadius: radiusMd,
            borderSide: BorderSide(color: scheme.primary, width: 2)),
        errorBorder: OutlineInputBorder(
            borderRadius: radiusMd,
            borderSide: BorderSide(color: scheme.error)),
      ),
      chipTheme: ChipThemeData(
        shape: RoundedRectangleBorder(borderRadius: radiusMd),
        side: BorderSide(color: scheme.outlineVariant),
      ),
      dividerTheme: DividerThemeData(
          color: scheme.outlineVariant, thickness: 1, space: 1),
      listTileTheme: ListTileThemeData(
        iconColor: scheme.onSurfaceVariant,
        textColor: scheme.onSurface,
      ),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: scheme.surface,
        indicatorColor: scheme.primaryContainer,
        elevation: 0,
      ),
      dialogTheme: DialogThemeData(
        backgroundColor: scheme.surface,
        shape: const RoundedRectangleBorder(
            borderRadius:
                BorderRadius.all(Radius.circular(AppTokens.radiusLg))),
      ),
      bottomSheetTheme: BottomSheetThemeData(
        backgroundColor: scheme.surface,
        shape: const RoundedRectangleBorder(
          borderRadius:
              BorderRadius.vertical(top: Radius.circular(AppTokens.radiusLg)),
        ),
      ),
      snackBarTheme: SnackBarThemeData(
        backgroundColor: scheme.inverseSurface,
        contentTextStyle: TextStyle(color: scheme.onInverseSurface),
        behavior: SnackBarBehavior.floating,
        shape: RoundedRectangleBorder(borderRadius: radiusMd),
      ),
      floatingActionButtonTheme: FloatingActionButtonThemeData(
        backgroundColor: scheme.primary,
        foregroundColor: scheme.onPrimary,
        elevation: 0,
        shape: RoundedRectangleBorder(borderRadius: radiusMd),
      ),
      switchTheme: SwitchThemeData(
        thumbColor: WidgetStateProperty.resolveWith(
          (states) => states.contains(WidgetState.selected)
              ? scheme.onPrimary
              : scheme.outline,
        ),
        trackColor: WidgetStateProperty.resolveWith(
          (states) => states.contains(WidgetState.selected)
              ? scheme.primary
              : scheme.surfaceContainerHighest,
        ),
      ),
      checkboxTheme: CheckboxThemeData(
        fillColor: WidgetStateProperty.resolveWith(
          (states) => states.contains(WidgetState.selected)
              ? scheme.primary
              : Colors.transparent,
        ),
        checkColor: WidgetStatePropertyAll(scheme.onPrimary),
        side: BorderSide(color: scheme.outline),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(AppTokens.radiusSm / 2),
        ),
      ),
      radioTheme: RadioThemeData(
        fillColor: WidgetStateProperty.resolveWith(
          (states) => states.contains(WidgetState.selected)
              ? scheme.primary
              : scheme.onSurfaceVariant,
        ),
      ),
      progressIndicatorTheme: ProgressIndicatorThemeData(
        color: scheme.primary,
        linearTrackColor: scheme.outlineVariant,
        circularTrackColor: scheme.outlineVariant,
      ),
      sliderTheme: SliderThemeData(
        activeTrackColor: scheme.primary,
        inactiveTrackColor: scheme.surfaceContainerHighest,
        thumbColor: scheme.primary,
      ),
      segmentedButtonTheme: SegmentedButtonThemeData(
        style: SegmentedButton.styleFrom(
          minimumSize: minSize,
          shape: buttonShape,
          side: BorderSide(color: scheme.outline),
          selectedBackgroundColor: scheme.primaryContainer,
          selectedForegroundColor: scheme.onPrimaryContainer,
        ),
      ),
      tabBarTheme: TabBarThemeData(
        labelColor: scheme.primary,
        unselectedLabelColor: scheme.onSurfaceVariant,
        indicatorColor: scheme.primary,
        dividerColor: scheme.outlineVariant,
      ),
      badgeTheme: BadgeThemeData(
        backgroundColor: scheme.error,
        textColor: scheme.onError,
      ),
      tooltipTheme: TooltipThemeData(
        decoration: BoxDecoration(
          color: scheme.inverseSurface,
          borderRadius: BorderRadius.circular(AppTokens.radiusSm),
        ),
        textStyle: TextStyle(color: scheme.onInverseSurface),
      ),
      popupMenuTheme: PopupMenuThemeData(
        color: scheme.surface,
        shape: RoundedRectangleBorder(borderRadius: radiusMd),
        elevation: 0,
      ),
      expansionTileTheme: ExpansionTileThemeData(
        iconColor: scheme.onSurfaceVariant,
        collapsedIconColor: scheme.onSurfaceVariant,
        shape: const Border(),
        collapsedShape: const Border(),
      ),
    );
  }}

  static ThemeData light() => _base(const ColorScheme(
{scheme(light, 'Brightness.light')}
      ));

  static ThemeData dark() => _base(const ColorScheme(
{scheme(dark, 'Brightness.dark')}
      ));
}}
"""


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("design_md", help="path to DESIGN.md")
    ap.add_argument("-o", "--output", help="output .dart path (default: stdout)")
    ap.add_argument("--strict", action="store_true",
                    help="exit 1 if any contrast pair is below WCAG AA "
                         "(theme is still written)")
    args = ap.parse_args(argv)
    if args.output:
        if not args.output.endswith(".dart"):
            print("error: --output must be a .dart path; refusing "
                  "to overwrite an arbitrary file", file=sys.stderr)
            return 2
        if os.path.islink(args.output):
            print("error: --output is a symlink; refusing to write "
                  "through it", file=sys.stderr)
            return 2
    try:
        if os.path.getsize(args.design_md) > 1_000_000:
            print("error: DESIGN.md larger than 1 MB; refusing",
                  file=sys.stderr)
            return 2
        with open(args.design_md, encoding="utf-8") as f:
            brand, data = parse_design_md(f.read())
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    dart = generate(brand, data)
    failures = 0
    for label, ratio, minimum in contrast_report(data):
        ok = ratio >= minimum
        failures += 0 if ok else 1
        print(f"contrast {label}: {ratio:.2f}:1 "
              f"({'ok' if ok else f'BELOW {minimum:g}:1 — fix DESIGN.md'})",
              file=sys.stderr)
    if failures:
        print(f"warning: {failures} contrast pair(s) below WCAG AA; "
              "the theme was still generated", file=sys.stderr)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(dart)
        print(f"wrote {args.output}", file=sys.stderr)
    else:
        sys.stdout.write(dart)
    return 1 if failures and args.strict else 0


if __name__ == "__main__":
    raise SystemExit(main())
