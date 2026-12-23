# Flutter Taste example app

Real Flutter builds of the three before/after example screens.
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

Regenerate the README screenshots (real golden renders, Inter
aliased to the SDK's bundled Roboto, MaterialIcons loaded):

```sh
GENERATE_SCREENSHOTS=1 FLUTTER_ROOT=<flutter-sdk> flutter test \
  test/generate_screenshots_test.dart --update-goldens
python3 ../../tools/make_before_after.py   # composite + GIF (Pillow)
```

Verified 2026-12-20 on Flutter 3.50.3 / Dart 3.14.3.
