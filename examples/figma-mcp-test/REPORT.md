# Figma MCP test — honest report (updated 2026-12-20 19:58 WIB)
- Live Figma file (user's account, created via browser after user sign-in):
  (live Figma file link withheld from the public repo; frame "Tagihan Kos", 360x800)
  frame "Tagihan Kos" 360x800: title Tagihan Kos, Rp850.000, Jatuh tempo 25 Desember,
  rows Sewa kamar Rp650.000 / Listrik Rp120.000 / WiFi Rp80.000, teal button Bayar Sekarang.
- MCP live handshake re-attempted 2026-12-20: POST https://mcp.figma.com/mcp initialize
  -> HTTP 401 Unauthorized, WWW-Authenticate Bearer, OAuth protected-resource metadata
  (scope mcp:connect). Auth wall confirmed again: remote MCP requires the user to complete
  OAuth sign-in inside an MCP client; assistant cannot complete OAuth as the user, and no
  token was requested or used. get_variable_defs / get_design_context / get_screenshot
  have therefore NOT been live-tested.
- Skill loop (figma-verify Path A): screen updated to live-file content
  (examples/flutter_app/lib/tagihan_screen.dart), golden render flutter.png 720x1600
  (real Flutter render, test passed), baseline target.png is a spec-rendered
  export-equivalent @2x, NOT a Figma export.
- figma_diff vs spec-rendered baseline: similarity 92.86% (target 98%), foreground
  46.90%, SSIM 0.8745. Superseded the same evening by a real Figma PNG export
  (figma-export.png, exported 2026-12-20 ~20:04 WIB): 5-iteration loop reached
  96.98% similarity, 69.54% foreground, SSIM 0.9405 — above 90%, below the 98%
  target. Full evidence: PROOF.md in this folder.
- taste_lint on screen: 23 findings (spec-literal hardcoded colors/sizes); production
  version should use generated theme tokens.
- To finish true MCP live test: user connects Figma MCP in their agent client and completes
  OAuth (free plan: 20 read calls/month), then get_variable_defs -> get_design_context ->
  get_screenshot on the file above (max 3 read calls/frame per skill budget), diff vs flutter.png.
