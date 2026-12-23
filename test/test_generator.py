#!/usr/bin/env python3
"""Tests for tools/design_md_to_theme.py — run: python3 -m unittest discover test"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import design_md_to_theme as g

SAMPLE = """# WarungKu

## Colors
- primary: #0F766E
- accent: #F59E0B
- background: #FAFAF9
- text: #1C1917

## Typography
- fontFamily: Inter
- body: 15

## Spacing
- base: 4

## Radius
- medium: 12
"""


class TestGenerator(unittest.TestCase):
    def test_parse_brand_and_colors(self):
        brand, data = g.parse_design_md(SAMPLE)
        self.assertEqual(brand, "WarungKu")
        self.assertEqual(data["colors"]["primary"], "#0F766E")
        self.assertEqual(data["colors"]["accent"], "#F59E0B")

    def test_defaults_fill_missing(self):
        brand, data = g.parse_design_md("# X\n\n## Colors\n- primary: #123456\n")
        self.assertEqual(data["colors"]["accent"], "#123456")  # falls back to primary
        self.assertEqual(data["typography"]["body"], "15")
        self.assertEqual(data["radius"]["large"], "16")

    def test_bad_hex_rejected(self):
        with self.assertRaises(ValueError):
            g.parse_design_md("# X\n\n## Colors\n- primary: teal\n")

    def test_generate_contains_theme(self):
        brand, data = g.parse_design_md(SAMPLE)
        dart = g.generate(brand, data)
        for needle in ["ThemeData light()", "ThemeData dark()",
                       "Color(0xFF0F766E)", "AppTokens", "useMaterial3: true",
                       "minTouchTarget = 48"]:
            self.assertIn(needle, dart)

    def test_contrast_math(self):
        self.assertAlmostEqual(g.contrast("#000000", "#FFFFFF"), 21.0, places=1)
        self.assertGreaterEqual(g.contrast("#1C1917", "#FAFAF9"), 4.5)

    def test_dark_derivation_differs(self):
        self.assertNotEqual(g.darken("#FAFAF9", 0.06), "#FAFAF9")
        self.assertEqual(g.on_color("#000000"), "#FFFFFF")
        self.assertEqual(g.on_color("#FFFFFF"), "#000000")


if __name__ == "__main__":
    unittest.main()


class TestGeneratorAuditFixes(unittest.TestCase):
    """Regressions from the 2026-12-20 full audit."""

    def parse(self, body):
        return g.parse_design_md("# X\n\n## Colors\n- primary: #0F766E\n" + body)

    def test_typo_key_rejected_not_defaulted(self):
        with self.assertRaises(ValueError):
            g.parse_design_md("# X\n## Colors\n- primari: #112233\n")

    def test_missing_primary_rejected(self):
        with self.assertRaises(ValueError):
            g.parse_design_md("# X\n## Colors\n- accent: #112233\n")
        with self.assertRaises(ValueError):
            g.parse_design_md("")

    def test_case_bold_comment_and_units_accepted(self):
        brand, data = g.parse_design_md(
            "# X\n## Colors\n- **Primary**: #112233 // brand\n"
            "## Typography\n- body: 15px\n## Radius\n- small: 8dp\n")
        self.assertEqual(data["colors"]["primary"], "#112233")
        self.assertEqual(data["typography"]["body"], "15")
        self.assertEqual(data["radius"]["small"], "8")

    def test_alpha_color_rejected(self):
        with self.assertRaises(ValueError):
            g.parse_design_md("# X\n## Colors\n- primary: #80112233\n")

    def test_font_injection_rejected(self):
        with self.assertRaises(ValueError):
            self.parse("## Typography\n- fontFamily: Inter'; evil(); //\n")

    def test_out_of_range_numbers_rejected(self):
        for body in ["## Radius\n- small: -8\n",
                     "## Spacing\n- base: 0\n",
                     "## Typography\n- body: 200\n",
                     "## Typography\n- body: 11\n"]:
            with self.assertRaises(ValueError, msg=body):
                self.parse(body)

    def test_full_color_scheme_roles_emitted(self):
        brand, data = g.parse_design_md(SAMPLE)
        dart = g.generate(brand, data)
        for role in ["primaryContainer", "onPrimaryContainer",
                     "secondaryContainer", "errorContainer",
                     "onSurfaceVariant", "outline", "outlineVariant",
                     "surfaceContainerLow", "surfaceContainerHighest",
                     "inverseSurface", "surfaceTint",
                     "primaryFixed", "primaryFixedDim",
                     "onPrimaryFixed", "onPrimaryFixedVariant",
                     "secondaryFixed", "tertiaryFixed",
                     "surfaceDim", "surfaceBright"]:
            # light + dark
            self.assertEqual(dart.count(role + ":"), 2, role)

    def test_example_contrast_all_pairs_pass(self):
        brand, data = g.parse_design_md(SAMPLE)
        for label, ratio, minimum in g.contrast_report(data):
            self.assertGreaterEqual(ratio, minimum, label)

    def test_example_app_theme_copy_in_sync(self):
        root = os.path.join(os.path.dirname(__file__), "..")
        with open(os.path.join(root, "examples/app_theme.dart")) as f:
            generated = f.read()
        with open(os.path.join(
                root, "examples/flutter_app/lib/theme/app_theme.dart")) as f:
            self.assertEqual(generated, f.read())

    def test_bundled_skill_script_matches_tools(self):
        root = os.path.join(os.path.dirname(__file__), "..")
        with open(os.path.join(root, "tools/design_md_to_theme.py")) as f:
            tools = f.read()
        with open(os.path.join(
                root, "skills/design-system/scripts/design_md_to_theme.py")) as f:
            self.assertEqual(tools, f.read())


class TestAudit3Regressions(unittest.TestCase):
    def test_duplicate_key_rejected(self):
        with self.assertRaises(ValueError):
            g.parse_design_md("## Colors\n- primary: #111111\n"
                              "- primary: #222222\n")

    def test_decorated_heading_bom_and_bold_value(self):
        brand, data = g.parse_design_md(
            "\ufeff# Café\n## 🎨 Colors:\n- primary: **#0F766E**\n")
        self.assertEqual(brand, "Café")
        self.assertEqual(data["colors"]["primary"], "#0F766E")

    def test_code_fence_not_parsed(self):
        with self.assertRaises(ValueError):
            g.parse_design_md("```\n## Colors\n- primary: #0F766E\n```\n")

    def test_strict_exit_on_contrast_failure(self):
        import tempfile, os
        with tempfile.NamedTemporaryFile(
                "w", suffix=".md", delete=False) as f:
            f.write("## Colors\n- primary: #FACC15\n")
            path = f.name
        try:
            self.assertEqual(g.main([path]), 0)
            self.assertEqual(g.main([path, "--strict"]), 1)
        finally:
            os.unlink(path)


class FifthAuditGuards(unittest.TestCase):
    def test_output_must_be_dart_and_not_symlink(self):
        import tempfile, pathlib
        with tempfile.TemporaryDirectory() as td:
            design = pathlib.Path(td) / "DESIGN.md"
            design.write_text("## Colors\n- primary: #0F766E\n")
            self.assertEqual(g.main(
                [str(design), "-o", str(pathlib.Path(td) / "x.txt")]), 2)
            victim = pathlib.Path(td) / "victim.dart"
            victim.write_text("keep")
            link = pathlib.Path(td) / "link.dart"
            link.symlink_to(victim)
            self.assertEqual(g.main(
                [str(design), "-o", str(link)]), 2)
            self.assertEqual(victim.read_text(), "keep")
