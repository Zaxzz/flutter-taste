"""Validate the optional Figma MCP example configs and skill docs.

No live Figma account is involved: these tests only check that the
shipped example configs parse, point at the official endpoints,
stay in sync between repo root and the bundled skill copy, and
that the skill/README keep the rate-limit + PNG-fallback guidance
that makes the MCP path safe on a 20-calls/month seat.
"""

import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
REMOTE_URL = "https://mcp.figma.com/mcp"
DESKTOP_URL = "http://127.0.0.1:3845/mcp"


def load(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


class McpConfigTest(unittest.TestCase):
    def test_root_example_parses_and_points_at_official_servers(self):
        cfg = load(".mcp.json.example")
        servers = cfg["mcpServers"]
        self.assertEqual(servers["figma"]["url"], REMOTE_URL)
        self.assertEqual(servers["figma"]["type"], "http")
        # Remote-only example: shipping both makes clients pick
        # the desktop server and lose remote-only tools.
        self.assertNotIn("figma-desktop", servers)

    def test_bundled_skill_copy_matches_root_example(self):
        # Skill installs copy only the skill folder, so the bundled
        # reference must not drift from the root example.
        self.assertEqual(
            load(".mcp.json.example"),
            load("skills/figma-verify/references/mcp-config.example.json"),
        )

    def test_no_credentials_in_example_configs(self):
        for rel in (".mcp.json.example",
                    "skills/figma-verify/references/mcp-config.example.json"):
            text = (ROOT / rel).read_text(encoding="utf-8").lower()
            for marker in ("token", "authorization", "api_key", "apikey",
                           "figd_", "bearer"):
                self.assertNotIn(marker, text, f"{marker} in {rel}")

    def test_skill_documents_both_paths_limits_and_fallback(self):
        skill = (ROOT / "skills/figma-verify/SKILL.md").read_text(
            encoding="utf-8")
        for needle in (REMOTE_URL, DESKTOP_URL, "get_variable_defs",
                       "get_design_context", "get_screenshot",
                       "20 read calls", "Fallback to Path A",
                       "never call MCP inside fix iterations"):
            self.assertIn(needle, skill)

    def test_readme_documents_optional_mcp_with_limit_warning(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in ("Optional: Figma MCP", REMOTE_URL,
                       "20 read-tool calls per month",
                       ".mcp.json.example"):
            self.assertIn(needle, readme)


if __name__ == "__main__":
    unittest.main()
