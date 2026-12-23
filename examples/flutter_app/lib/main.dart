import 'package:flutter/material.dart';

import 'before_screens.dart';
import 'screens.dart';
import 'theme/app_theme.dart';

void main() => runApp(const FlutterTasteExamplesApp());

class FlutterTasteExamplesApp extends StatelessWidget {
  const FlutterTasteExamplesApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Flutter Taste examples',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.light(),
      darkTheme: AppTheme.dark(),
      themeMode: ThemeMode.system,
      home: const _Gallery(),
    );
  }
}

class _Gallery extends StatelessWidget {
  const _Gallery();

  @override
  Widget build(BuildContext context) {
    final screens = <(String, Widget)>[
      ('Warung POS — after', const KasirAfterScreen()),
      ('Warung POS — before', const KasirBeforeScreen()),
      ('Student finance — after', const FinanceAfterScreen()),
      ('Student finance — before', const FinanceBeforeScreen()),
      ('Laundry tracking — after', const LaundryAfterScreen()),
      ('Laundry tracking — before', const LaundryBeforeScreen()),
    ];
    return Scaffold(
      appBar: AppBar(title: const Text('Flutter Taste examples')),
      body: ListView(
        padding: const EdgeInsets.all(AppTokens.spaceMd),
        children: [
          for (final (label, screen) in screens)
            Padding(
              padding: const EdgeInsets.only(bottom: AppTokens.spaceSmd),
              child: OutlinedButton(
                onPressed: () => Navigator.of(context).push(
                  MaterialPageRoute<void>(builder: (_) => screen),
                ),
                child: Align(
                  alignment: Alignment.centerLeft,
                  child: Text(label),
                ),
              ),
            ),
        ],
      ),
    );
  }
}
