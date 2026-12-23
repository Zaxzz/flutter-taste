# Flutter Taste example app

Real Flutter builds of the three before/after example screens.
This app is **test-only**: there are no platform folders
(android/ios/web), so `flutter run` will not work — `flutter
analyze` and `flutter test` below are the supported entry points.
The After screens consume the generated theme
(`lib/theme/app_theme.dart`, generated from `../DESIGN.md` — keep
it in sync by regenerating, a Python test enforces the copy);
the Before screens are deliberately generic AI output.

```sh
flutter pub get
flutter analyze   # no errors; info-level deprecation note for
                  # package:flutter/material.dart on Flutter ≥3.47
flutter test      # light/dark, 320dp at 2x text, empty state
```

Regenerate the README screenshots (real golden renders using the
bundled Inter in `assets/fonts/`, OFL — see
`assets/fonts/Inter-LICENSE.txt`; `test/font_helper.dart` loads it,
with the SDK's Roboto only as a fallback if the Inter assets are
missing, plus MaterialIcons from the SDK):

```sh
GENERATE_SCREENSHOTS=1 FLUTTER_ROOT=<flutter-sdk> flutter test \
  test/generate_screenshots_test.dart --update-goldens
python3 ../../tools/make_before_after.py   # composite + GIF (Pillow)
```

Verified 2026-12-20 on Flutter 3.50.3 / Dart 3.14.3.
