/// Regenerates the README before/after screenshots from real Flutter
/// renders. Opt-in because it needs a real font file (the test
/// fallback font renders text as boxes):
///
///   GENERATE_SCREENSHOTS=1 flutter test \
///     test/generate_screenshots_test.dart --update-goldens
///
/// Screenshots use the bundled Inter (assets/fonts/, OFL) loaded by
/// font_helper.dart (FLUTTER_ROOT must be set for MaterialIcons);
/// the SDK's Roboto is only a fallback if the Inter assets are
/// missing.
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_taste_examples/before_screens.dart';
import 'package:flutter_taste_examples/screens.dart';
import 'package:flutter_taste_examples/theme/app_theme.dart';

import 'font_helper.dart';

void main() {
  final enabled = Platform.environment['GENERATE_SCREENSHOTS'] == '1';
  // Real file IO must run in setUpAll, not the fake-async test body.
  setUpAll(loadExampleFonts);

  testWidgets('generate before/after screenshots', (tester) async {
    tester.view.physicalSize = const Size(720, 1600);
    tester.view.devicePixelRatio = 2;
    addTearDown(tester.view.reset);

    const screens = <String, Widget>{
      '../../kasir-umkm/before': KasirBeforeScreen(),
      '../../kasir-umkm/after': KasirAfterScreen(),
      '../../finance-student/before': FinanceBeforeScreen(),
      '../../finance-student/after': FinanceAfterScreen(),
      '../../laundry/before': LaundryBeforeScreen(),
      '../../laundry/after': LaundryAfterScreen(),
    };
    for (final entry in screens.entries) {
      await tester.pumpWidget(
        MaterialApp(
          debugShowCheckedModeBanner: false,
          theme: AppTheme.light(),
          home: entry.value,
        ),
      );
      await tester.pump();
      await expectLater(
        find.byType(MaterialApp),
        matchesGoldenFile('${entry.key}.png'),
      );
    }
  }, skip: !enabled);
}
