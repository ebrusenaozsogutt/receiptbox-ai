import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:receiptbox/core/widgets/split_row.dart';

Future<void> _pump(WidgetTester tester, double width, String label) async {
  await tester.pumpWidget(
    Directionality(
      textDirection: TextDirection.ltr,
      child: Align(
        alignment: Alignment.topLeft,
        child: SizedBox(
          width: width,
          child: SplitRow(
            start: Text(label, key: const Key('start')),
            end: const SizedBox(key: Key('end'), width: 100, height: 20),
          ),
        ),
      ),
    ),
  );
}

void main() {
  testWidgets('side by side when there is room: the end part is on the right', (
    tester,
  ) async {
    await _pump(tester, 400, 'Market');

    expect(tester.getTopLeft(find.byKey(const Key('end'))).dx, 300);
    expect(tester.getTopLeft(find.byKey(const Key('end'))).dy, 0);
    expect(tester.getSize(find.byKey(const Key('start'))).width, 400 - 100 - 8);
  });

  testWidgets('stacked when the label would keep less than 40 %', (
    tester,
  ) async {
    await _pump(tester, 150, 'Market');

    expect(tester.takeException(), isNull);
    final start = tester.getRect(find.byKey(const Key('start')));
    final end = tester.getRect(find.byKey(const Key('end')));
    expect(end.top, greaterThanOrEqualTo(start.bottom)); // under the label
    expect(end.right, 150); // still on the right
  });

  testWidgets('stacked rather than breaking a word of the label', (
    tester,
  ) async {
    // 300 - 100 - 8 = 192 would be over 40 %, but the word is wider than that.
    await _pump(tester, 300, 'W' * 40);

    final start = tester.getRect(find.byKey(const Key('start')));
    final end = tester.getRect(find.byKey(const Key('end')));
    expect(end.top, greaterThanOrEqualTo(start.bottom));
  });
}
