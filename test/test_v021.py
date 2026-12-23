#!/usr/bin/env python3
"""v0.2.1 regressions: cross-file lint, audit ceiling, CI golden
gate, contributing/templates, flutter_lints."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import audit_score
import figma_diff
import taste_lint as lint

ROOT = os.path.join(os.path.dirname(__file__), "..")

PALETTE = """
import 'package:flutter/material.dart';
class Palette {
  static const brand = Color(0xFF7C3AED);
  static const pad = 13.0;
}
const gap = 7.0;
Color accent() => const Color(0xFF00FF00);
double get inset => 11;
"""
TOKENS = "class AppTokens { static const spaceMd = 16.0; }\n"
SCREEN = """
import 'palette.dart';
import 'tokens.dart' as t;
Widget build() => Container(
  color: Palette.brand,
  padding: EdgeInsets.all(Palette.pad),
  margin: EdgeInsets.all(gap),
  child: SizedBox(width: t.AppTokens.spaceMd,
    child: Container(color: accent(),
      padding: EdgeInsets.all(inset))));
"""


def write_tree(tmp):
    lib = os.path.join(tmp, "lib")
    os.makedirs(lib)
    paths = {}
    for name, text in (("palette.dart", PALETTE),
                       ("tokens.dart", TOKENS),
                       ("screen.dart", SCREEN)):
        paths[name] = os.path.join(lib, name)
        with open(paths[name], "w") as f:
            f.write(text)
    return paths


class TestCrossFileLint(unittest.TestCase):
    def test_imported_constants_flagged_tokens_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = write_tree(tmp)
            texts = {p: open(p).read() for p in paths.values()}
            external = lint.build_external_index(texts)
            findings = lint.lint_text(
                texts[paths["screen.dart"]], paths["screen.dart"],
                external=external)
            rules = [f["rule"] for f in findings]
            self.assertEqual(rules.count("hardcoded-color"), 2)
            self.assertEqual(rules.count("off-token-spacing"), 3)
            self.assertTrue(all("palette.dart" in f["text"]
                                for f in findings))

    def test_no_import_no_cross_file_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = write_tree(tmp)
            texts = {p: open(p).read() for p in paths.values()}
            external = lint.build_external_index(texts)
            findings = lint.lint_text(
                "Widget b() => Container(color: Palette.brand);",
                os.path.join(tmp, "lib", "other.dart"),
                external=external)
            self.assertEqual(findings, [])

    def test_prefixed_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = write_tree(tmp)
            texts = {p: open(p).read() for p in paths.values()}
            external = lint.build_external_index(texts)
            screen = ("import 'palette.dart' as p;\n"
                      "Widget b() => Container(color: p.Palette.brand,"
                      " padding: EdgeInsets.all(p.gap));")
            findings = lint.lint_text(screen, paths["screen.dart"],
                                      external=external)
            self.assertEqual({f["rule"] for f in findings},
                             {"hardcoded-color", "off-token-spacing"})

    def test_ambiguous_cross_file_name_dropped(self):
        texts = {
            "lib/a.dart": "const gap = 7.0;\n",
            "lib/b.dart": "const gap = 9.0;\n",
        }
        self.assertNotIn("gap", lint.build_external_index(texts))

    def test_single_file_follows_imports_via_main(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = write_tree(tmp)
            self.assertEqual(
                lint.main([paths["screen.dart"], "--strict"]), 1)

    def test_function_getter_and_reassignment(self):
        code = """
        Color brand() => const Color(0xFF000000);
        double get pad => 13;
        Widget b() => Container(color: brand(),
          padding: EdgeInsets.all(pad));
        """
        rules = {f["rule"] for f in lint.lint_text(code, "s.dart")}
        self.assertEqual(rules, {"hardcoded-color",
                                 "off-token-spacing"})
        reassigned = """
        void f() { var pad = 13.0; pad = 16.0;
          print(EdgeInsets.all(pad)); }
        """
        self.assertEqual(lint.lint_text(reassigned, "s.dart"), [])


class TestAuditScore(unittest.TestCase):
    def test_ceiling_from_findings(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = write_tree(tmp)
            result = audit_score.audit([paths["screen.dart"]])
            self.assertEqual(result["findings"], 5)
            self.assertEqual(result["deductions"]["color"], 4)
            self.assertEqual(result["deductions"]["spacing"], 3)
            self.assertEqual(result["score_ceiling"], 93)

    def test_clean_screen_ceiling_100_and_states(self):
        result = audit_score.audit(
            [os.path.join(ROOT, "examples/flutter_app/lib/screens.dart")])
        self.assertEqual(result["score_ceiling"], 100)
        self.assertTrue(result["state_code_present"]["empty"])

    def test_icon_button_without_tooltip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "s.dart")
            with open(path, "w") as f:
                f.write("Widget b() => IconButton("
                        "icon: Icon(Icons.add), onPressed: () {});")
            result = audit_score.audit([path])
            self.assertEqual(result["icon_buttons_without_tooltip"], 1)
            self.assertEqual(result["deductions"]["touch"], 3)


class TestGoldenGate(unittest.TestCase):
    def test_similarity_gate_passes_where_both_fails(self):
        design = os.path.join(
            ROOT, "examples/figma-mcp-test/figma-export.png")
        build = os.path.join(ROOT, "examples/figma-mcp-test/flutter.png")
        self.assertEqual(figma_diff.main(
            [design, build, "--target", "95",
             "--gate", "similarity"]), 0)
        self.assertEqual(figma_diff.main([design, build]), 1)


class TestRepoHygiene(unittest.TestCase):
    def read(self, *parts):
        with open(os.path.join(ROOT, *parts)) as f:
            return f.read()

    def test_bundled_copies_in_sync(self):
        for tool, bundled in (
                ("taste_lint.py", "skills/ui-audit/scripts/taste_lint.py"),
                ("audit_score.py",
                 "skills/ui-audit/scripts/audit_score.py"),
                ("figma_diff.py",
                 "skills/figma-verify/scripts/figma_diff.py")):
            self.assertEqual(self.read("tools", tool),
                             self.read(*bundled.split("/")), tool)

    def test_contributing_and_templates_exist(self):
        for rel in ("CONTRIBUTING.md",
                    ".github/ISSUE_TEMPLATE/bug_report.md",
                    ".github/ISSUE_TEMPLATE/feature_request.md",
                    ".github/pull_request_template.md"):
            self.assertTrue(os.path.isfile(os.path.join(ROOT, rel)), rel)

    def test_ci_hardening_and_golden_step(self):
        ci = self.read(".github/workflows/ci.yml")
        self.assertIn("permissions:\n  contents: read", ci)
        self.assertIn("timeout-minutes:", ci)
        self.assertIn("concurrency:", ci)
        self.assertIn("--gate similarity", ci)
        self.assertIn('"3.10"', ci)
        # Actions pinned to full SHAs, not floating tags.
        for line in ci.splitlines():
            if "uses:" in line:
                ref = line.split("@")[1].split()[0]
                self.assertEqual(len(ref), 40, line)
                int(ref, 16)

    def test_flutter_lints_wired(self):
        self.assertIn("flutter_lints:",
                      self.read("examples/flutter_app/pubspec.yaml"))
        self.assertIn(
            "include: package:flutter_lints/flutter.yaml",
            self.read("examples/flutter_app/analysis_options.yaml"))


if __name__ == "__main__":
    unittest.main()
