#!/usr/bin/env python3
"""Tests for tools/taste_lint.py — run: python3 -m unittest discover test"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import taste_lint as lint


class TestTasteLint(unittest.TestCase):
    def rules(self, text, path="lib/screen.dart"):
        return {f["rule"] for f in lint.lint_text(text, path)}

    def test_catches_slop(self):
        text = """
        Container(
          color: Color(0xFF7C3AED),
          padding: EdgeInsets.all(13),
          decoration: BoxDecoration(
            gradient: LinearGradient(colors: [Colors.purple, Colors.blue]),
            boxShadow: [BoxShadow(blurRadius: 20)],
          ),
          child: Text('Halo', style: TextStyle(fontSize: 17)),
        )
        """
        self.assertEqual(
            self.rules(text),
            {"hardcoded-color", "material-color", "hardcoded-font-size",
             "gradient", "shadow", "off-token-spacing"})

    def test_token_code_is_clean(self):
        text = """
        Padding(
          padding: EdgeInsets.all(AppTokens.spaceMd),
          child: Text('Halo',
              style: Theme.of(context).textTheme.titleMedium),
        )
        """
        self.assertEqual(self.rules(text), set())

    def test_theme_file_exempt_and_ignore_file(self):
        slop = "final c = Color(0xFF000000);"
        self.assertEqual(self.rules(slop, "lib/theme/app_theme.dart"), set())
        self.assertEqual(
            self.rules("// taste-lint: ignore-file\n" + slop), set())

    def test_emoji_icon_flagged(self):
        self.assertIn("emoji-icon",
                      self.rules("Text('\U0001F525 Promo')"))

    def test_bundled_skill_script_matches_tools(self):
        root = os.path.join(os.path.dirname(__file__), "..")
        with open(os.path.join(root, "tools/taste_lint.py")) as f:
            tools = f.read()
        with open(os.path.join(
                root, "skills/ui-audit/scripts/taste_lint.py")) as f:
            self.assertEqual(tools, f.read())

    def test_example_app_after_screens_clean_before_flagged(self):
        root = os.path.join(os.path.dirname(__file__), "..")
        with open(os.path.join(
                root, "examples/flutter_app/lib/screens.dart")) as f:
            self.assertEqual(lint.lint_text(f.read(), "screens.dart"), [])
        with open(os.path.join(
                root, "examples/flutter_app/lib/before_screens.dart")) as f:
            before = f.read().replace("taste-lint: ignore-file", "")
        self.assertGreater(len(lint.lint_text(before, "before.dart")), 20)


if __name__ == "__main__":
    unittest.main()


class TestAudit3Regressions(unittest.TestCase):
    def test_multiline_spacing_caught(self):
        code = "padding: EdgeInsets.only(\n  left: 13,\n  top: 7,\n),"
        rules = [f["rule"] for f in lint.lint_text(code, "lib/s.dart")]
        self.assertIn("off-token-spacing", rules)
        code = "SizedBox(\n  height: 13,\n)"
        rules = [f["rule"] for f in lint.lint_text(code, "lib/s.dart")]
        self.assertIn("off-token-spacing", rules)

    def test_color_constructors_and_radius_literal(self):
        code = ("final a = Color.fromARGB(255, 1, 2, 3);\n"
                "final b = BorderRadius.circular(13);")
        rules = [f["rule"] for f in lint.lint_text(code, "lib/s.dart")]
        self.assertIn("hardcoded-color", rules)
        self.assertIn("hardcoded-radius", rules)

    def test_ignore_file_must_be_comment(self):
        code = ("final s = 'taste-lint: ignore-file';\n"
                "final c = Color(0xFF000000);")
        self.assertTrue(lint.lint_text(code, "lib/s.dart"))
        code = "// taste-lint: ignore-file\nfinal c = Color(0xFF000000);"
        self.assertEqual(lint.lint_text(code, "lib/s.dart"), [])


class FifthAuditBypasses(unittest.TestCase):
    def rules(self, code, path="screen.dart"):
        return {f["rule"] for f in lint.lint_text(code, path)}

    def test_ignore_marker_in_string_or_block_comment(self):
        for code in ("final s = '// taste-lint: ignore-file';\n"
                     "final c = Color(0xFF000000);",
                     "/* // taste-lint: ignore-file */\n"
                     "final c = Color(0xFF000000);",
                     "final c = Color(0xFF000000);\n"
                     "// taste-lint: ignore-file"):
            self.assertIn("hardcoded-color", self.rules(code))

    def test_legit_ignore_file_at_top(self):
        code = "// taste-lint: ignore-file\nfinal c = Color(0xFF000000);"
        self.assertEqual(lint.lint_text(code, "screen.dart"), [])

    def test_exempt_filename_anchored(self):
        code = "final c = Color(0xFF000000);"
        self.assertIn("hardcoded-color",
                      self.rules(code, "checkout_theme.dart"))
        self.assertIn("hardcoded-color", self.rules(code, "notheme.dart"))
        self.assertEqual(lint.lint_text(code, "app_theme.dart"), [])

    def test_directional_insets_flagged(self):
        self.assertIn("off-token-spacing", self.rules(
            "EdgeInsetsDirectional.only(start: 13, top: 7)"))
        self.assertEqual(lint.lint_text(
            "EdgeInsetsDirectional.all(AppTokens.spaceMd)",
            "screen.dart"), [])

    def test_cupertino_allowlist(self):
        self.assertEqual(lint.lint_text(
            "CupertinoColors.systemBackground", "screen.dart"), [])
        self.assertIn("cupertino-color",
                      self.rules("CupertinoColors.systemBlue"))

    def test_multiline_and_spaced_rules(self):
        for code in ("Color(\n 0xFF7C3AED)", "Color (0xFF7C3AED)",
                     "TextStyle(fontSize:\n 17)",
                     "BorderRadius.circular(\n 13)"):
            self.assertTrue(self.rules(code), code)

    def test_color_constructors_and_typography(self):
        self.assertIn("hardcoded-color", self.rules(
            "HSLColor.fromAHSL(1, 270, 0.8, 0.5).toColor()"))
        self.assertIn("hardcoded-letter-spacing",
                      self.rules("TextStyle(letterSpacing: 3.7)"))
        self.assertIn("hardcoded-font-family",
                      self.rules("TextStyle(fontFamily: 'Comic Sans')"))

    def test_elevation_blur_icon_emoji_escape(self):
        self.assertIn("shadow", self.rules("Card(elevation: 24)"))
        self.assertIn("glassmorphism", self.rules(
            "BackdropFilter(filter: ImageFilter.blur(sigmaX: 20))"))
        self.assertIn("icon-size",
                      self.rules("Icon(Icons.home, size: 37)"))
        self.assertIn("emoji-icon",
                      self.rules(r"Text('\u{1F525} Promo')"))

    def test_block_comment_clean_and_spacing_numbers(self):
        self.assertEqual(lint.lint_text(
            "/* Color(0xFF000000) EdgeInsets.all(13) */",
            "screen.dart"), [])
        for code in ("EdgeInsets.all(1e2)", "EdgeInsets.all(.5)",
                     "EdgeInsets.all(AppTokens.whatever * 999)"):
            self.assertIn("off-token-spacing", self.rules(code), code)
        self.assertEqual(lint.lint_text(
            "EdgeInsets.all(AppTokens.spaceMd / 2)", "screen.dart"), [])
