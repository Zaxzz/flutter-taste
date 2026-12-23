import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_taste_examples/tagihan_screen.dart';
import 'font_helper.dart';
import 'package:flutter_taste_examples/theme/app_theme.dart';

void main() {
  final enabled = Platform.environment['GENERATE_SCREENSHOTS'] == '1';
  setUpAll(loadExampleFonts);
  testWidgets('tagihan golden', (tester) async {
    tester.view.physicalSize = const Size(720, 1600);
    tester.view.devicePixelRatio = 2;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(MaterialApp(debugShowCheckedModeBanner: false, theme: AppTheme.light(), home: const TagihanKosScreen()));
    await tester.pump();
    await expectLater(find.byType(MaterialApp),
        matchesGoldenFile('../../figma-mcp-test/flutter.png'));
  }, skip: !enabled);
}
