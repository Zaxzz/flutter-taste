import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_taste_examples/before_screens.dart';
import 'package:flutter_taste_examples/screens.dart';
import 'package:flutter_taste_examples/theme/app_theme.dart';

import 'font_helper.dart';

Future<void> pumpScreen(
  WidgetTester tester,
  Widget screen, {
  Brightness brightness = Brightness.light,
  Size size = const Size(360, 800),
  double textScale = 1,
}) async {
  tester.view.physicalSize = size;
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(
    MaterialApp(
      debugShowCheckedModeBanner: false,
      theme:
          brightness == Brightness.light ? AppTheme.light() : AppTheme.dark(),
      builder: (context, child) => MediaQuery(
        data: MediaQuery.of(context)
            .copyWith(textScaler: TextScaler.linear(textScale)),
        child: child!,
      ),
      home: screen,
    ),
  );
  await tester.pump();
}

void main() {
  setUpAll(loadExampleFonts);
  const afterScreens = <String, Widget>{
    'kasir': KasirAfterScreen(),
    'finance': FinanceAfterScreen(),
    'laundry': LaundryAfterScreen(),
  };

  for (final entry in afterScreens.entries) {
    testWidgets('${entry.key} after renders light and dark', (tester) async {
      await pumpScreen(tester, entry.value);
      expect(tester.takeException(), isNull);
      await pumpScreen(tester, entry.value, brightness: Brightness.dark);
      expect(tester.takeException(), isNull);
    });

    testWidgets('${entry.key} after survives 320dp at 2x text', (tester) async {
      await pumpScreen(
        tester,
        entry.value,
        size: const Size(320, 700),
        textScale: 2,
      );
      expect(tester.takeException(), isNull);
    });
  }

  testWidgets('before screens render', (tester) async {
    for (final screen in const [
      KasirBeforeScreen(),
      FinanceBeforeScreen(),
      LaundryBeforeScreen(),
    ]) {
      await pumpScreen(tester, screen);
      expect(tester.takeException(), isNull);
    }
  });

  testWidgets('empty state offers the filling action', (tester) async {
    var tapped = false;
    await pumpScreen(
      tester,
      Scaffold(
        body: EmptyState(
          icon: Icons.receipt_long_outlined,
          message: 'Belum ada transaksi bulan ini',
          actionLabel: 'Catat pengeluaran',
          onAction: () => tapped = true,
        ),
      ),
    );
    await tester.tap(find.text('Catat pengeluaran'));
    expect(tapped, isTrue);
  });
}
