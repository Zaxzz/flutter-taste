#!/usr/bin/env python3
"""v0.2 regressions: expressive profile, variable lint, figma setup."""
import os
import struct
import sys
import tempfile
import unittest
import zlib

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import design_md_to_theme as g
import figma_setup as fs
import taste_lint as lint

ROOT = os.path.join(os.path.dirname(__file__), "..")
BASE = "## Colors\n- primary: #0F766E\n- accent: #F59E0B\n"


def rules(code, profile="clean"):
    return {f["rule"] for f in lint.lint_text(code, "screen.dart", profile)}


class TestExpressiveProfile(unittest.TestCase):
    def test_clean_is_default_and_flat(self):
        brand, data = g.parse_design_md(BASE)
        self.assertEqual(data["style"]["profile"], "clean")
        dart = g.generate(brand, data)
        self.assertIn("styleProfile = 'clean'", dart)
        self.assertIn("brandGradient = null", dart)
        self.assertIn("glassBlurSigma = 0", dart)
        self.assertIn("playfulMotion = false", dart)

    def test_expressive_emits_gradient_tokens(self):
        brand, data = g.parse_design_md(
            BASE + "## Style\n- profile: expressive\n"
                   "- gradientFrom: #7C3AED\n- gradientTo: #2563EB\n")
        dart = g.generate(brand, data)
        self.assertIn("styleProfile = 'expressive'", dart)
        self.assertIn("Color(0xFF7C3AED)", dart)
        self.assertIn("Color(0xFF2563EB)", dart)
        self.assertIn("glassBlurSigma = 16", dart)
        self.assertIn("playfulMotion = true", dart)

    def test_expressive_gradient_defaults_to_brand(self):
        _, data = g.parse_design_md(
            BASE + "## Style\n- profile: expressive\n")
        self.assertEqual(data["style"]["gradientFrom"], "#0F766E")
        self.assertEqual(data["style"]["gradientTo"], "#F59E0B")

    def test_gradient_under_clean_rejected(self):
        with self.assertRaises(ValueError):
            g.parse_design_md(
                BASE + "## Style\n- gradientFrom: #7C3AED\n")

    def test_bad_profile_and_gradient_hex_rejected(self):
        with self.assertRaises(ValueError):
            g.parse_design_md(BASE + "## Style\n- profile: wild\n")
        with self.assertRaises(ValueError):
            g.parse_design_md(
                BASE + "## Style\n- profile: expressive\n"
                       "- gradientFrom: purple\n")


class TestVariableLint(unittest.TestCase):
    def test_numeric_variable_spacing_and_font(self):
        self.assertIn("off-token-spacing", rules(
            "final pad = 13;\n"
            "Padding(padding: EdgeInsets.all(pad))"))
        self.assertIn("hardcoded-font-size", rules(
            "final size = 17;\nTextStyle(fontSize: size)"))
        self.assertIn("hardcoded-radius", rules(
            "const r = 13;\nBorderRadius.circular(r)"))

    def test_color_variable_and_alias_chain(self):
        code = ("const brand = Color(0xFF7C3AED);\n"
                "final c = brand;\nContainer(color: c)")
        self.assertIn("hardcoded-color", rules(code))
        findings = lint.lint_text(code, "screen.dart")
        usage = [f for f in findings if f["line"] == 3]
        self.assertTrue(any("defined line" in f["text"] for f in usage))

    def test_token_variable_is_clean(self):
        self.assertEqual(rules(
            "final pad = AppTokens.spaceMd;\n"
            "Padding(padding: EdgeInsets.all(pad))"), set())
        self.assertEqual(rules(
            "final c = scheme.primary;\nContainer(color: c)"), set())

    def test_expressive_profile_allows_gradient_glass(self):
        code = ("final g = LinearGradient(colors: []);\n"
                "BoxDecoration(gradient: g)\n"
                "BackdropFilter(filter: ImageFilter.blur(sigmaX: 8))")
        self.assertIn("gradient", rules(code))
        self.assertIn("glassmorphism", rules(code))
        expressive = rules(code, "expressive")
        self.assertNotIn("gradient", expressive)
        self.assertNotIn("glassmorphism", expressive)

    def test_expressive_still_flags_other_slop(self):
        self.assertIn("hardcoded-color", rules(
            "Container(color: Color(0xFF000000))", "expressive"))


def make_png(path, width, height):
    def chunk(ctype, data):
        return (struct.pack(">I", len(data)) + ctype + data +
                struct.pack(">I", zlib.crc32(ctype + data) & 0xFFFFFFFF))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    raw = b"".join(b"\x00" + b"\xff\xff\xff" * width
                   for _ in range(height))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
                chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


class TestFigmaSetup(unittest.TestCase):
    def test_png_size_and_generate(self):
        with tempfile.TemporaryDirectory() as td:
            png = os.path.join(td, "figma.png")
            make_png(png, 720, 1600)
            self.assertEqual(fs.png_size(png), (720, 1600))
            dart = fs.generate("package:app/home.dart", "HomeScreen",
                               "package:app/theme.dart", "AppTheme.light()",
                               "Inter", "assets/fonts/Inter.ttf",
                               720, 1600, 2.0, "home.png")
            for needle in ("setUpAll(_loadFonts)",
                           "FontLoader('Inter')",
                           "MaterialIcons",
                           "Size(720, 1600)",
                           "devicePixelRatio = 2",
                           "TextScaler.linear(1.0)",
                           "matchesGoldenFile('goldens/home.png')"):
                self.assertIn(needle, dart)

    def test_cli_refusals(self):
        with tempfile.TemporaryDirectory() as td:
            png = os.path.join(td, "figma.png")
            make_png(png, 721, 1600)
            out = os.path.join(td, "t_test.dart")
            base = ["--png", png, "--screen-import", "package:app/h.dart",
                    "--screen-class", "HomeScreen",
                    "--theme-import", "package:app/theme.dart",
                    "-o", out]
            # 721 not divisible by DPR 2
            self.assertEqual(fs.main(base + ["--dpr", "2"]), 2)
            self.assertEqual(fs.main(base), 0)
            # overwrite without --force
            self.assertEqual(fs.main(base), 2)
            self.assertEqual(fs.main(base + ["--force"]), 0)

    def test_bundled_copy_in_sync(self):
        with open(os.path.join(ROOT, "tools/figma_setup.py")) as f:
            tools = f.read()
        with open(os.path.join(
                ROOT, "skills/figma-verify/scripts/figma_setup.py")) as f:
            self.assertEqual(tools, f.read())


if __name__ == "__main__":
    unittest.main()
