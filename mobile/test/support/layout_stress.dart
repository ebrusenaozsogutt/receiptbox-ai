import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

/// The phone sizes and system font sizes every main screen must survive (owner report
/// 2026-12-13: a real phone with a large font showed overflows the emulator never did).
/// The full matrix runs with `--dart-define=FULL_STRESS=true` (about ten minutes); the normal
/// run covers the worst case and a common phone, so CI stays fast.
const fullStress = bool.fromEnvironment('FULL_STRESS');

const stressWidths = [320.0, 360.0, 412.0];
const stressTextScales = [1.0, 1.3, 1.6, 2.0];

/// The worst case, used where one run per screen is enough.
const worstWidth = 320.0;
const worstTextScale = 2.0;

/// Sets a phone of [width] dp with the system font at [textScale]. The screen is tall, so that
/// lazily built lists lay out every row (an overflow below the fold would otherwise be missed).
void setStressPhone(
  WidgetTester tester, {
  required double width,
  required double textScale,
  double height = 2400,
}) {
  tester.view.physicalSize = Size(width * 3, height * 3);
  tester.view.devicePixelRatio = 3;
  tester.platformDispatcher.textScaleFactorTestValue = textScale;
  addTearDown(tester.view.reset);
  addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
}

/// Runs [body] and collects every layout overflow reported meanwhile ("A RenderFlex overflowed
/// by 8.0 pixels on the bottom"), instead of failing on the first one, so a run shows all of them.
/// Other errors are passed on unchanged.
Future<List<String>> collectOverflows(Future<void> Function() body) async {
  final overflows = <String>[];
  final previous = FlutterError.onError;
  FlutterError.onError = (details) {
    final text = details.exceptionAsString();
    if (text.contains('overflowed')) {
      overflows.add('${_creator(details)}: ${_side(text)}');
    } else {
      previous?.call(details);
    }
  };
  try {
    await body();
  } finally {
    FlutterError.onError = previous;
  }
  // The same place overflows once per frame: each place is reported once.
  return overflows.toSet().toList();
}

/// "right" or "bottom" (the pixel count changes with the font, the place does not).
String _side(String text) =>
    RegExp(r'on the (\w+)').firstMatch(text)?.group(1) ??
    text.split('\n').first;

/// Where the overflowing widget was created ("lib/.../budgets_screen.dart:157"), taken from the
/// error report ("The relevant error-causing widget was: Row ..."), so a failure points at the
/// source line.
String _creator(FlutterErrorDetails details) {
  final match = RegExp(r'(lib/[\w/]+\.dart:\d+)')
      .firstMatch(details.toString());
  return match?.group(1) ?? 'unknown place';
}
