import 'package:flutter/material.dart';

/// Matched to the real Figma export (examples/figma-mcp-test/figma-export.png)
/// via the figma-verify loop; see examples/figma-mcp-test/PROOF.md.
class TagihanKosScreen extends StatelessWidget {
  const TagihanKosScreen({super.key});
  static const _ink = Color(0xFF171717);
  static const _sec = Color(0xFF525252);
  static const _teal = Color(0xFF0F766E);
  static const _hair = Color(0xFFE5E5E5);

  @override
  Widget build(BuildContext context) {
    const rows = [
      ('Sewa kamar', 'Rp650.000'),
      ('Listrik', 'Rp120.000'),
      ('WiFi', 'Rp80.000'),
    ];
    return Scaffold(
      backgroundColor: Colors.white,
      body: Padding(
        padding: const EdgeInsets.fromLTRB(24, 40.5, 24, 28),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text('Tagihan Kos',
                style: TextStyle(
                    fontSize: 21.5,
                    fontWeight: FontWeight.w700,
                    color: _ink,
                    height: 1.2)),
            const SizedBox(height: 38),
            const Text('Rp850.000',
                style: TextStyle(
                    fontSize: 42,
                    fontWeight: FontWeight.w700,
                    color: _ink,
                    height: 1.1)),
            const SizedBox(height: 12),
            const Text('Jatuh tempo 25 Desember',
                style: TextStyle(fontSize: 14.6, color: _sec, height: 1.3)),
            const SizedBox(height: 41),
            const Divider(height: 1, thickness: 1, color: _hair),
            for (final r in rows) ...[
              SizedBox(
                height: 55,
                child: Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text(r.$1,
                          style: const TextStyle(
                              fontSize: 15, color: _ink, height: 1.3)),
                      Text(r.$2,
                          style: const TextStyle(
                              fontSize: 15, color: _ink, height: 1.3)),
                    ]),
              ),
              if (r != rows.last)
                const Divider(height: 1, thickness: 1, color: _hair),
            ],
            const Spacer(),
            SizedBox(
              width: double.infinity,
              height: 56,
              child: FilledButton(
                onPressed: () {},
                style: FilledButton.styleFrom(
                    backgroundColor: _teal,
                    shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(16))),
                child: const Text('Bayar Sekarang',
                    style:
                        TextStyle(fontSize: 17, fontWeight: FontWeight.w600)),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
