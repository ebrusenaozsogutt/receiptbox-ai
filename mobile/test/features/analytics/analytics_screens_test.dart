import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:receiptbox/features/analytics/domain/analytics_models.dart';
import 'package:receiptbox/features/transactions/domain/spending_category.dart';

import '../../support/fakes.dart';

Future<TestApp> _open(
  WidgetTester tester,
  String button, {
  void Function(TestApp app)? seed,
}) async {
  tester.view.physicalSize = const Size(800, 3000);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  final app = await TestApp.signedIn();
  seed?.call(app);
  await tester.pumpWidget(app.app());
  await tester.pumpAndSettle();
  await tester.tap(find.text('Harcamalar').last);
  await tester.pumpAndSettle();
  await tester.tap(find.byKey(const Key('open_analytics')));
  await tester.pumpAndSettle();
  if (button.isNotEmpty) {
    await tester.tap(find.byKey(Key(button)));
    await tester.pumpAndSettle();
  }
  return app;
}

void _seed(TestApp app) {
  app.analytics
    ..byCategory = const SpendingGroups(
      totalMinor: 354000,
      groups: [
        SpendingGroup(key: 'GROCERY', label: 'Market', totalMinor: 304000),
        SpendingGroup(key: 'FUEL', label: 'Yakıt', totalMinor: 50000),
      ],
    )
    ..byMerchant = const SpendingGroups(
      totalMinor: 354000,
      groups: [
        SpendingGroup(key: 'Migros', label: 'Migros', totalMinor: 304000),
        SpendingGroup(key: 'Shell', label: 'Shell', totalMinor: 50000),
      ],
    )
    ..comparison = const Comparison(
      aTotalMinor: 354000,
      bTotalMinor: 152000,
      deltaMinor: 202000,
      deltaPct: 132.9,
      topCategories: [
        CategoryChange(
          category: SpendingCategory.grocery,
          aMinor: 304000,
          bMinor: 152000,
          deltaMinor: 152000,
        ),
      ],
    );
}

void main() {
  group('the analytics screen', () {
    testWidgets(
      'shows the month by category and merchant, and the comparison',
      (tester) async {
        final app = await _open(tester, '', seed: _seed);

        expect(find.text('Analiz'), findsOneWidget);
        expect(
          find.text('Kasım 2026'),
          findsOneWidget,
        ); // the period (fixed clock)
        expect(find.byKey(const Key('analytics_total')), findsOneWidget);
        expect(find.text('3.540,00 TL'), findsWidgets);
        expect(find.text('Migros'), findsOneWidget);
        expect(find.text('+2.020,00 TL (%132,9)'), findsOneWidget);
        expect(
          find.byKey(const Key('analytics_change_GROCERY')),
          findsOneWidget,
        );
        final calls = app.analytics.spendingCalls;
        expect(calls.first.from, DateTime(2026, 11));
        expect(calls.first.to, DateTime(2026, 11, 30));
      },
    );

    testWidgets('the AI sentence is shown when there is one', (tester) async {
      await _open(
        tester,
        '',
        seed: (app) {
          _seed(app);
          app.analytics.commentaryAnswer =
              'Bu ay harcaman Market yüzünden arttı.';
        },
      );
      expect(find.byKey(const Key('analytics_commentary')), findsOneWidget);
      expect(
        find.text('Bu ay harcaman Market yüzünden arttı.'),
        findsOneWidget,
      );
    });

    testWidgets('a failing AI shows nothing, the rest still works', (
      tester,
    ) async {
      await _open(
        tester,
        '',
        seed: (app) {
          _seed(app);
          app.analytics.commentaryError = Exception('down');
        },
      );
      expect(find.byKey(const Key('analytics_commentary')), findsNothing);
      expect(find.text('Migros'), findsOneWidget);
    });

    testWidgets('week and year use their own ranges', (tester) async {
      final app = await _open(tester, '', seed: _seed);

      await tester.tap(find.text('Hafta'));
      await tester.pumpAndSettle();
      final week = app.analytics.spendingCalls.last;
      expect(week.from, DateTime(2026, 11, 16)); // Monday of 20 November 2026
      expect(week.to, DateTime(2026, 11, 22));

      await tester.tap(find.text('Yıl'));
      await tester.pumpAndSettle();
      expect(app.analytics.spendingCalls.last.from, DateTime(2026));
      expect(find.byKey(const Key('analytics_trend')), findsOneWidget);
    });

    // Owner request 2026-12-04: the week view showed only this week, with no way back.
    testWidgets(
      'the arrows go to earlier periods and back, never into the future',
      (tester) async {
        final app = await _open(tester, '', seed: _seed);
        final next = find.byKey(const Key('analytics_next'));
        expect(tester.widget<IconButton>(next).onPressed, isNull);

        await tester.tap(find.byKey(const Key('analytics_prev')));
        await tester.pumpAndSettle();
        expect(find.text('Ekim 2026'), findsOneWidget);
        expect(app.analytics.spendingCalls.last.from, DateTime(2026, 10));
        expect(app.analytics.spendingCalls.last.to, DateTime(2026, 10, 31));

        await tester.tap(next);
        await tester.pumpAndSettle();
        expect(find.text('Kasım 2026'), findsOneWidget);
        expect(tester.widget<IconButton>(next).onPressed, isNull);
      },
    );

    testWidgets('another period starts again at today', (tester) async {
      final app = await _open(tester, '', seed: _seed);
      await tester.tap(find.byKey(const Key('analytics_prev')));
      await tester.pumpAndSettle();

      await tester.tap(find.text('Hafta'));
      await tester.pumpAndSettle();

      final week = app.analytics.spendingCalls.last;
      expect(week.from, DateTime(2026, 11, 16));
      expect(week.groupBy, 'day');
    });

    testWidgets('a week is drawn day by day', (tester) async {
      await _open(
        tester,
        '',
        seed: (app) {
          _seed(app);
          app.analytics.byTime['day'] = const SpendingGroups(
            totalMinor: 30000,
            groups: [
              SpendingGroup(
                key: '2026-11-18',
                label: '2026-11-18',
                totalMinor: 30000,
              ),
            ],
          );
        },
      );
      await tester.tap(find.text('Hafta'));
      await tester.pumpAndSettle();

      expect(find.text('Günlere göre'), findsOneWidget);
      for (final day in ['Pzt', 'Sal', 'Çar', 'Per', 'Cum', 'Cmt', 'Paz']) {
        expect(find.text(day), findsOneWidget);
      }
      expect(find.text('En yüksek: 300,00 TL'), findsOneWidget);
    });
  });

  group('the budgets screen', () {
    testWidgets('lists every category and the limits with their use', (
      tester,
    ) async {
      await _open(
        tester,
        'open_budgets',
        seed: (app) => app.analytics.budgetAnswer = const [
          BudgetUsage(
            category: SpendingCategory.grocery,
            limitMinor: 600000,
            spentMinor: 510000,
            pct: 85,
            state: BudgetState.warning,
          ),
        ],
      );

      expect(find.text('Bütçeler'), findsWidgets);
      expect(find.text('%85'), findsOneWidget);
      expect(find.text('5.100,00\u00A0TL / 6.000,00\u00A0TL'), findsOneWidget);
      expect(find.byKey(const Key('budget_over_GROCERY')), findsNothing);
      for (final category in SpendingCategory.values) {
        expect(find.byKey(Key('budget_${category.key}')), findsOneWidget);
      }
      // The categories without a budget are a compact section of their own.
      final addSection = find.byKey(const Key('budgets_add_section'));
      expect(find.text('Bütçe ekle'), findsOneWidget);
      expect(
        find.descendant(of: addSection, matching: find.byType(InkWell)),
        findsNWidgets(SpendingCategory.values.length - 1),
      );
      expect(
        find.descendant(
          of: addSection,
          matching: find.byKey(const Key('budget_GROCERY')),
        ),
        findsNothing,
      );
    });

    // Owner report 2026-12-13: "%2668 · 5.336,20 TL / 200,00 TL" did not fit.
    testWidgets('a budget far over its limit says by how much, %999+ at most', (
      tester,
    ) async {
      await _open(
        tester,
        'open_budgets',
        seed: (app) => app.analytics.budgetAnswer = const [
          BudgetUsage(
            category: SpendingCategory.grocery,
            limitMinor: 20000,
            spentMinor: 533620,
            pct: 2668,
            state: BudgetState.over,
          ),
        ],
      );

      expect(find.text('%999+'), findsOneWidget);
      expect(find.text('5.336,20\u00A0TL / 200,00\u00A0TL'), findsOneWidget);
      expect(find.text('5.136,20 TL aşıldı'), findsOneWidget);
    });

    testWidgets('a limit is typed and saved', (tester) async {
      final app = await _open(tester, 'open_budgets');

      await tester.tap(find.byKey(const Key('budget_FUEL')));
      await tester.pumpAndSettle();
      final save = find.byKey(const Key('budget_save'));
      expect(
        tester.widget<TextButton>(save).onPressed,
        isNull,
      ); // nothing typed yet
      await tester.enterText(
        find.byKey(const Key('budget_limit_field')),
        '2.500',
      );
      await tester.pump();
      await tester.tap(save);
      await tester.pumpAndSettle();

      expect(app.analytics.putBudgets.single, (
        category: SpendingCategory.fuel,
        limitMinor: 250000,
      ));
      expect(find.text('Yakıt bütçesi kaydedildi.'), findsOneWidget);
    });

    testWidgets('a limit can be deleted', (tester) async {
      final app = await _open(
        tester,
        'open_budgets',
        seed: (app) => app.analytics.budgetAnswer = const [
          BudgetUsage(
            category: SpendingCategory.home,
            limitMinor: 100000,
            spentMinor: 0,
            pct: 0,
            state: BudgetState.ok,
          ),
        ],
      );

      await tester.tap(find.byKey(const Key('budget_HOME')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const Key('budget_delete')));
      await tester.pumpAndSettle();

      expect(app.analytics.deletedBudgets, [SpendingCategory.home]);
    });
  });

  // Owner report 2026-12-13 (DECISIONS P-122): "+24.351,75 TL (%8117,2)" against 300 TL.
  group('the change in percent', () {
    test('is shown only when it means something', () {
      expect(shownChangePct(132.9, 152000), 132.9);
      expect(shownChangePct(-40.0, 152000), -40.0);
      expect(shownChangePct(200.0, 10000), 200.0);
      expect(
        shownChangePct(200.1, 152000),
        isNull,
      ); // more than three times as much
      expect(
        shownChangePct(50.0, 9999),
        isNull,
      ); // the previous period is under 100 TL
      expect(shownChangePct(null, 152000), isNull);
    });

    testWidgets('a tiny previous period shows the TL difference only', (
      tester,
    ) async {
      await _open(
        tester,
        '',
        seed: (app) => app.analytics.comparison = const Comparison(
          aTotalMinor: 2465175,
          bTotalMinor: 30000,
          deltaMinor: 2435175,
          deltaPct: 8117.2,
          topCategories: [],
        ),
      );

      expect(find.text('+24.351,75 TL'), findsOneWidget);
      expect(find.textContaining('%8117'), findsNothing);
      expect(find.text('Önceki dönem: 300,00 TL'), findsOneWidget);
    });
  });

  test('a budget percentage label has at most four characters of number', () {
    expect(budgetPctLabel(85), '%85');
    expect(budgetPctLabel(999), '%999');
    expect(budgetPctLabel(2668), '%999+');
  });

  test('the bars inside a week and a month', () {
    final days = dayBars(
      DateTime(2026, 11, 16),
      const SpendingGroups(
        totalMinor: 500,
        groups: [
          SpendingGroup(
            key: '2026-11-22',
            label: '2026-11-22',
            totalMinor: 500,
          ),
        ],
      ),
    );
    expect(days.map((d) => d.label), [
      'Pzt',
      'Sal',
      'Çar',
      'Per',
      'Cum',
      'Cmt',
      'Paz',
    ]);
    expect(days.last.totalMinor, 500);

    // December 2026 starts on a Tuesday: the first week is 1-6, the last one 28-31.
    final weeks = weekBars(
      DateTime(2026, 12),
      DateTime(2026, 12, 31),
      const SpendingGroups(
        totalMinor: 700,
        groups: [
          SpendingGroup(key: '2026-W49', label: '2026-11-30', totalMinor: 700),
        ],
      ),
    );
    expect(weeks.map((w) => w.label), [
      '1-6',
      '7-13',
      '14-20',
      '21-27',
      '28-31',
    ]);
    expect(weeks.first.totalMinor, 700);
    expect(
      shiftPeriod(AnalyticsPeriod.month, DateTime(2026, 1, 31), -1),
      DateTime(2025, 12),
    );
    expect(
      shiftPeriod(AnalyticsPeriod.week, DateTime(2026, 12, 4), -1),
      DateTime(2026, 11, 27),
    );
  });

  test('period ranges', () {
    final week = periodRange(
      AnalyticsPeriod.week,
      DateTime(2026, 11, 1),
    ); // a Sunday
    expect(week.from, DateTime(2026, 10, 26));
    expect(week.previousTo, DateTime(2026, 10, 25));
    final month = periodRange(AnalyticsPeriod.month, DateTime(2026, 3, 31));
    expect(month.to, DateTime(2026, 3, 31));
    expect(month.previousFrom, DateTime(2026, 2));
    expect(month.previousTo, DateTime(2026, 2, 28));
    final year = periodRange(AnalyticsPeriod.year, DateTime(2026, 6, 1));
    expect(year.previousFrom, DateTime(2025));
  });
}
