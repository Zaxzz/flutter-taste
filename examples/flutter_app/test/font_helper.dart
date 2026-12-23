import 'dart:io';

import 'package:flutter/services.dart';

/// Loads the bundled Inter (assets/fonts/, OFL) under the theme's
/// Inter family so tests measure real text instead of the square
/// fallback test font; the SDK's Roboto is only a fallback if the
/// Inter assets are missing. MaterialIcons come from the SDK.
/// No-op unless FLUTTER_ROOT is set.
Future<void> loadExampleFonts() async {
  final root = Platform.environment['FLUTTER_ROOT'];
  if (root == null) return;
  final dir = '$root/bin/cache/artifacts/material_fonts';
  final loader = FontLoader('Inter');
  var added = false;
  // Prefer the bundled Inter (same family the theme declares); the Roboto
  // alias is only a fallback when the assets are missing.
  final bundled = [
    'assets/fonts/Inter-Regular.ttf',
    'assets/fonts/Inter-Medium.ttf',
    'assets/fonts/Inter-SemiBold.ttf',
    'assets/fonts/Inter-Bold.ttf',
  ].where((p) => File(p).existsSync()).toList();
  final names = bundled.isNotEmpty
      ? bundled
      : ['Roboto-Regular', 'Roboto-Medium', 'Roboto-Bold']
          .map((n) => '$dir/$n.ttf')
          .toList();
  for (final path in names) {
    final file = File(path);
    if (file.existsSync()) {
      added = true;
      loader.addFont(file.readAsBytes().then((b) => ByteData.view(b.buffer)));
    }
  }
  if (added) await loader.load();
  final icons = File('$dir/MaterialIcons-Regular.otf');
  if (icons.existsSync()) {
    final iconLoader = FontLoader('MaterialIcons')
      ..addFont(icons.readAsBytes().then((b) => ByteData.view(b.buffer)));
    await iconLoader.load();
  }
}
