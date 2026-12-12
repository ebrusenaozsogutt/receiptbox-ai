import 'package:riverpod_annotation/riverpod_annotation.dart';

import '../../../core/utils/date_format.dart';
import '../domain/analytics_models.dart';
import 'analytics_api.dart';

part 'analytics_providers.g.dart';

/// "Now" for the analytics screens (tests replace it to get fixed months).
@Riverpod(keepAlive: true)
DateTime Function() analyticsClock(Ref ref) => DateTime.now;

/// The month the home screen shows (the month picker changes it). Starts at this month.
@Riverpod(keepAlive: true)
class HomeMonth extends _$HomeMonth {
  @override
  DateTime build() {
    final now = ref.watch(analyticsClockProvider)();
    return DateTime(now.year, now.month);
  }

  void set(DateTime month) => state = DateTime(month.year, month.month);
}

/// The home screen of the chosen month. Invalidate it after anything that changes spending
/// (the Home tab does so whenever it is opened again).
@riverpod
Future<HomeData> homeData(Ref ref) {
  final month = ref.watch(homeMonthProvider);
  return ref.watch(analyticsApiProvider).home(month);
}

/// The home numbers of another month, for the payments card: tapping a bar of "Önümüzdeki
/// aylar" shows that month's payments. Refreshed together with the home screen.
@riverpod
Future<HomeData> paymentsOfMonth(Ref ref, DateTime month) {
  ref.watch(homeDataProvider);
  return ref.watch(analyticsApiProvider).home(month);
}

/// The budgets of this month (the budgets screen).
@riverpod
Future<List<BudgetUsage>> budgetList(Ref ref) =>
    ref.watch(analyticsApiProvider).budgets();

@riverpod
class AnalyticsPeriodController extends _$AnalyticsPeriodController {
  @override
  AnalyticsPeriod build() => AnalyticsPeriod.month;

  void set(AnalyticsPeriod period) => state = period;
}

/// How many periods back the screen looks (0 = this week / month / year, -1 = the one before).
/// Choosing another period starts again at 0. There is no future: it never goes above 0.
@riverpod
class AnalyticsOffset extends _$AnalyticsOffset {
  @override
  int build() {
    ref.watch(analyticsPeriodControllerProvider);
    return 0;
  }

  void previous() => state = state - 1;

  void next() {
    if (state < 0) state = state + 1;
  }
}

/// The range the analytics screen shows.
({DateTime from, DateTime to, DateTime previousFrom, DateTime previousTo})
_selectedRange(Ref ref) {
  final period = ref.watch(analyticsPeriodControllerProvider);
  final day = shiftPeriod(
    period,
    ref.watch(analyticsClockProvider)(),
    ref.watch(analyticsOffsetProvider),
  );
  return periodRange(period, day);
}

/// Everything the analytics screen shows for the chosen period (the AI commentary is loaded on
/// its own: it is optional and may be slow).
class AnalyticsView {
  const AnalyticsView({
    required this.period,
    required this.from,
    required this.to,
    required this.byCategory,
    required this.topMerchants,
    required this.comparison,
    required this.trend,
  });

  final AnalyticsPeriod period;
  final DateTime from;
  final DateTime to;
  final SpendingGroups byCategory;
  final SpendingGroups topMerchants;
  final Comparison comparison;

  /// The bars inside the period: days of the week, weeks of the month, months of the year.
  final List<TrendBar> trend;
}

@riverpod
Future<AnalyticsView> analyticsView(Ref ref) async {
  final period = ref.watch(analyticsPeriodControllerProvider);
  final api = ref.watch(analyticsApiProvider);
  final range = _selectedRange(ref);
  final results = await Future.wait([
    api.spending(from: range.from, to: range.to, groupBy: 'category'),
    api.spending(
      from: range.from,
      to: range.to,
      groupBy: 'merchant',
      limit: 10,
    ),
    api.compare(
      aFrom: range.from,
      aTo: range.to,
      bFrom: range.previousFrom,
      bTo: range.previousTo,
    ),
    switch (period) {
      AnalyticsPeriod.week => api.spending(
        from: range.from,
        to: range.to,
        groupBy: 'day',
      ),
      AnalyticsPeriod.month => api.spending(
        from: range.from,
        to: range.to,
        groupBy: 'week',
      ),
      AnalyticsPeriod.year => api.year(range.from.year),
    },
  ]);
  return AnalyticsView(
    period: period,
    from: range.from,
    to: range.to,
    byCategory: results[0] as SpendingGroups,
    topMerchants: results[1] as SpendingGroups,
    comparison: results[2] as Comparison,
    trend: switch (period) {
      AnalyticsPeriod.week => dayBars(range.from, results[3] as SpendingGroups),
      AnalyticsPeriod.month => weekBars(
        range.from,
        range.to,
        results[3] as SpendingGroups,
      ),
      AnalyticsPeriod.year => [
        for (final m in (results[3] as YearSummary).byMonth)
          TrendBar(
            label: formatMonthShortTr(m.month),
            totalMinor: m.totalMinor,
          ),
      ],
    },
  );
}

/// The AI's one or two sentences about the comparison; null when there are none. Never fails:
/// the screen shows nothing instead of an error.
@riverpod
Future<String?> comparisonCommentary(Ref ref) async {
  final range = _selectedRange(ref);
  try {
    return await ref
        .watch(analyticsApiProvider)
        .commentary(
          aFrom: range.from,
          aTo: range.to,
          bFrom: range.previousFrom,
          bTo: range.previousTo,
        );
  } on Object {
    return null;
  }
}
