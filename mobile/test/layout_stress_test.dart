// Every main screen at small widths and large system fonts (owner report 2026-12-13, DECISIONS
// P-120). The data is chosen to be hard (support/stress_data.dart). Any "RenderFlex overflowed"
// fails the test and names the place. The full matrix (3 widths x 4 font sizes) runs with
// `flutter test --dart-define=FULL_STRESS=true test/layout_stress_test.dart`.
import 'package:flutter_test/flutter_test.dart';
import 'package:intl/date_symbol_data_local.dart';

import 'support/layout_stress.dart';
import 'support/stress_data.dart';

void main() {
  setUpAll(() => initializeDateFormatting('tr_TR'));

  for (final screen in stressScreens.keys) {
    group(screen, () {
      final cases = fullStress
          ? [
              for (final width in stressWidths)
                for (final scale in stressTextScales) (width, scale),
            ]
          : const [(worstWidth, worstTextScale), (360.0, 1.3)];
      for (final (width, scale) in cases) {
        {
          testWidgets('has no overflow at $width dp, text x$scale', (
            tester,
          ) async {
            setStressPhone(tester, width: width, textScale: scale);
            final overflows = await collectOverflows(
              () => openStressScreen(tester, screen),
            );
            expect(overflows, isEmpty, reason: overflows.join('\n'));
          });
        }
      }
    });
  }
}
