import 'package:flutter_svg/flutter_svg.dart';
import 'package:go_router/go_router.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/theme/app_dimens.dart';
import '../../../core/theme/app_text_styles.dart';
import '../../../core/utils/date_format.dart';
import '../../../core/utils/money_format.dart';
import '../../../core/widgets/labeled_bars.dart';
import '../../../core/widgets/split_row.dart';
import '../../analytics/data/analytics_providers.dart';
import '../../analytics/domain/analytics_models.dart';
import '../../capture/presentation/review/review_widgets.dart' show CategoryDot;
import '../../products/presentation/product_widgets.dart';
import '../../transactions/domain/spending_category.dart';

/// The pieces of the home screen, built from the Figma frame "01 · Ana Sayfa".

/// "%8,8": one decimal with a comma, as Turkish writes it.
String percentTr(double value) =>
    '%${value.abs().toStringAsFixed(1).replaceAll('.', ',')}';

/// "↑ %8,8 · Ekim'e göre +1.520 TL", or a sentence when there is nothing to compare with.
String changeLabel(SpendingSummary spending) {
  if (spending.changePct == null) {
    return spending.totalMinor == 0
        ? 'Bu ay henüz harcama yok'
        : '${monthDativeTr(spending.previousMonth)} göre karşılaştırma yok';
  }
  final pct = shownChangePct(spending.changePct, spending.previousTotalMinor);
  final change = spending.changeMinor;
  final arrow = change > 0
      ? '↑'
      : change < 0
      ? '↓'
      : '→';
  final sign = change > 0 ? '+' : '';
  final percent = pct == null ? '' : '${percentTr(pct)} · ';
  return '$arrow $percent${monthDativeTr(spending.previousMonth)} '
      'göre $sign${formatMoneyWholeTl(change)}';
}

bool isSameMonth(DateTime a, DateTime b) =>
    a.year == b.year && a.month == b.month;

/// Header: greeting, month picker (left), settings and the bell (right).
class HomeHeader extends StatelessWidget {
  const HomeHeader({
    super.key,
    required this.month,
    required this.onBell,
    this.name,
  });

  /// The user's optional first name: "Merhaba, Ebru 👋"; without one "Merhaba 👋".
  final String? name;
  final DateTime month;
  final VoidCallback onBell;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                name == null || name!.trim().isEmpty
                    ? 'Merhaba 👋'
                    : 'Merhaba, ${name!.trim()} 👋',
                key: const Key('home_greeting'),
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: AppTextStyles.bodyS.copyWith(color: AppColors.textMuted),
              ),
              const SizedBox(height: AppSpacing.xxxs),
              Text(
                formatMonthTr(month),
                key: const Key('home_month'),
                style: AppTextStyles.titleL,
              ),
            ],
          ),
        ),
        IconButton(
          tooltip: 'Ayarlar',
          constraints: const BoxConstraints.tightFor(
            width: AppSizes.iconButton,
            height: AppSizes.iconButton,
          ),
          icon: const Icon(
            Icons.settings_outlined,
            size: AppSizes.icon,
            color: AppColors.textMuted,
          ),
          onPressed: () => context.push('/settings'),
        ),
        const SizedBox(width: AppSpacing.xs),
        Material(
          color: AppColors.surface,
          shape: RoundedRectangleBorder(
            borderRadius: AppRadius.circular(AppRadius.iconButtonBox),
            side: const BorderSide(color: AppColors.border),
          ),
          child: InkWell(
            key: const Key('home_bell'),
            customBorder: RoundedRectangleBorder(
              borderRadius: AppRadius.circular(AppRadius.iconButtonBox),
            ),
            onTap: onBell,
            child: SizedBox(
              width: AppSizes.iconButton,
              height: AppSizes.iconButton,
              child: Center(
                child: SvgPicture.asset(
                  'assets/icons/home_bell.svg',
                  width: AppSizes.bellIcon,
                  height: AppSizes.bellIcon,
                  semanticsLabel: 'Dikkat gerektirenler',
                ),
              ),
            ),
          ),
        ),
      ],
    );
  }
}

/// The dark teal card: the month's total and the change against the month before.
class SpendingHero extends StatelessWidget {
  const SpendingHero({super.key, required this.spending, required this.today});

  final SpendingSummary spending;
  final DateTime today;

  @override
  Widget build(BuildContext context) {
    final title = isSameMonth(spending.month, today)
        ? 'BU AYKİ HARCAMA'
        : '${upperTr(formatMonthTr(spending.month))} HARCAMASI';
    return Container(
      key: const Key('home_spending'),
      width: double.infinity,
      padding: const EdgeInsets.all(AppSpacing.xl),
      decoration: BoxDecoration(
        color: AppColors.primary,
        borderRadius: AppRadius.circular(AppRadius.xl),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            title,
            style: AppTextStyles.overline.copyWith(color: AppColors.onPrimary),
          ),
          const SizedBox(height: AppSpacing.xs),
          Text(
            formatMoneyTl(spending.totalMinor),
            key: const Key('home_spending_total'),
            style: AppTextStyles.display.copyWith(color: AppColors.onPrimary),
          ),
          const SizedBox(height: AppSpacing.xs),
          Container(
            padding: const EdgeInsets.symmetric(
              horizontal: AppSpacing.chipH,
              vertical: AppSpacing.chipV,
            ),
            decoration: BoxDecoration(
              color: AppColors.heroChip,
              borderRadius: AppRadius.circular(AppRadius.pill),
            ),
            child: Text(
              changeLabel(spending),
              key: const Key('home_change_chip'),
              style: AppTextStyles.caption.copyWith(color: AppColors.onPrimary),
            ),
          ),
        ],
      ),
    );
  }
}

/// A white card with the border and radius of the Figma cards.
class HomeCard extends StatelessWidget {
  const HomeCard({super.key, required this.child, this.padding});

  final Widget child;
  final EdgeInsetsGeometry? padding;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: padding ?? const EdgeInsets.all(AppSpacing.l),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: AppRadius.card,
        border: Border.all(color: AppColors.border),
      ),
      child: child,
    );
  }
}

/// A thin rounded bar: [fraction] (0..1) of [color] on [background].
class ProgressTrack extends StatelessWidget {
  const ProgressTrack({
    super.key,
    required this.fraction,
    required this.color,
    required this.background,
    required this.height,
    required this.radius,
  });

  final double fraction;
  final Color color;
  final Color background;
  final double height;
  final double radius;

  @override
  Widget build(BuildContext context) {
    return ClipRRect(
      borderRadius: AppRadius.circular(radius),
      child: Container(
        height: height,
        color: background,
        alignment: Alignment.centerLeft,
        child: FractionallySizedBox(
          widthFactor: fraction.clamp(0.0, 1.0),
          heightFactor: 1,
          child: DecoratedBox(
            decoration: BoxDecoration(
              color: color,
              borderRadius: AppRadius.circular(radius),
            ),
          ),
        ),
      ),
    );
  }
}

/// The rows of the home "Kategoriler" card: the largest categories first and "Diğer" always
/// last, as in the Figma frame; at most [max] rows ("Tümü" shows the rest).
List<CategoryAmount> homeCategoryRows(
  List<CategoryAmount> categories,
  int max,
) {
  final other = categories.where((c) => c.category == SpendingCategory.other);
  final named = categories.where((c) => c.category != SpendingCategory.other);
  return [...named.take(other.isEmpty ? max : max - 1), ...other];
}

/// "Kategoriler": the categories of the month with bars relative to the largest one.
class CategoryBreakdown extends StatelessWidget {
  const CategoryBreakdown({
    super.key,
    required this.categories,
    required this.onAll,
  });

  /// Most shown on the home screen; "Tümü" shows everything.
  static const int maxRows = 5;

  final List<CategoryAmount> categories;
  final VoidCallback onAll;

  @override
  Widget build(BuildContext context) {
    final rows = homeCategoryRows(categories, maxRows);
    final largest = rows.fold<int>(
      0,
      (m, c) => c.totalMinor > m ? c.totalMinor : m,
    );
    return HomeCard(
      key: const Key('home_categories'),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(child: Text('Kategoriler', style: AppTextStyles.titleM)),
              InkWell(
                key: const Key('home_all_categories'),
                onTap: onAll,
                child: Text(
                  'Tümü',
                  style: AppTextStyles.label.copyWith(color: AppColors.primary),
                ),
              ),
            ],
          ),
          if (rows.isEmpty) ...[
            const SizedBox(height: AppSpacing.m),
            Text(
              'Bu ay henüz harcama yok.',
              style: AppTextStyles.bodyS.copyWith(color: AppColors.textMuted),
            ),
          ],
          for (final row in rows) ...[
            const SizedBox(height: AppSpacing.m),
            Column(
              key: Key('home_category_${row.category.key}'),
              children: [
                SplitRow(
                  start: Row(
                    children: [
                      CategoryDot(color: row.category.color),
                      const SizedBox(width: AppSpacing.s),
                      Expanded(
                        child: Text(
                          row.category.label,
                          style: AppTextStyles.body,
                        ),
                      ),
                    ],
                  ),
                  end: Text(
                    formatMoneyWholeTl(row.totalMinor),
                    style: AppTextStyles.bodyStrong,
                  ),
                ),
                const SizedBox(height: AppSpacing.xs),
                ProgressTrack(
                  fraction: largest <= 0 ? 0 : row.totalMinor / largest,
                  color: row.category.color,
                  background: AppColors.surfaceAlt,
                  height: AppSizes.categoryTrack,
                  radius: AppRadius.track,
                ),
              ],
            ),
          ],
        ],
      ),
    );
  }
}

/// "Dikkat gerektirenler": returns ending within 7 days (İADE), warranties ending within 30 days
/// (GARANTİ) and budgets at 80 % or more, in the order the backend gives.
class AttentionSection extends StatelessWidget {
  const AttentionSection({
    super.key,
    required this.items,
    required this.onBudget,
    required this.onProduct,
  });

  final List<AttentionItem> items;
  final VoidCallback onBudget;
  final ValueChanged<String> onProduct;

  @override
  Widget build(BuildContext context) {
    final rows = [
      for (final item in items)
        if (item.budget != null || item.product != null) item,
    ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text('Dikkat gerektirenler', style: AppTextStyles.titleM),
        const SizedBox(height: AppSpacing.m),
        HomeCard(
          key: const Key('home_attention'),
          padding: const EdgeInsets.symmetric(
            horizontal: AppSpacing.l,
            vertical: AppSpacing.xxs,
          ),
          child: rows.isEmpty
              ? Padding(
                  padding: const EdgeInsets.symmetric(vertical: AppSpacing.m),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Şu an dikkat gerektiren bir şey yok.',
                        key: const Key('home_attention_empty'),
                        style: AppTextStyles.bodyS.copyWith(
                          color: AppColors.textMuted,
                        ),
                      ),
                      const SizedBox(height: AppSpacing.xxs),
                      // What would show here (owner question 2026-12-12).
                      Text(
                        'Bir bütçenin %80\'ine gelince, iade süresinin bitmesine 7 gün '
                        've garantinin bitmesine 30 gün kala burada uyarı görünür.',
                        key: const Key('home_attention_rules'),
                        style: AppTextStyles.caption.copyWith(
                          color: AppColors.textSubtle,
                        ),
                      ),
                    ],
                  ),
                )
              : Column(
                  children: [
                    for (var i = 0; i < rows.length; i++)
                      if (rows[i].product != null)
                        _DeadlineRow(
                          item: rows[i],
                          first: i == 0,
                          onTap: () => onProduct(rows[i].product!.productId),
                        )
                      else
                        _BudgetRow(
                          budget: rows[i].budget!,
                          first: i == 0,
                          onTap: onBudget,
                        ),
                  ],
                ),
        ),
      ],
    );
  }
}

/// İADE / GARANTİ row of the Figma frame: badge, product, "Trendyol · iade son günü 17 Kasım",
/// days left on the right (red for a return, orange for a warranty).
class _DeadlineRow extends StatelessWidget {
  const _DeadlineRow({
    required this.item,
    required this.first,
    required this.onTap,
  });

  final AttentionItem item;
  final bool first;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final product = item.product!;
    final isReturn = item.type == AttentionType.returnWindow;
    final kind = isReturn ? DeadlineKind.returnWindow : DeadlineKind.warranty;
    final what = isReturn ? 'iade son günü' : 'garanti bitişi';
    final day = DateFormatTr.dayMonth(product.endDate);
    return InkWell(
      key: Key('home_${isReturn ? 'return' : 'warranty'}_${product.productId}'),
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.symmetric(vertical: AppSpacing.m),
        decoration: BoxDecoration(
          border: first
              ? null
              : const Border(top: BorderSide(color: AppColors.border)),
        ),
        child: SplitRow(
          gap: AppSpacing.m,
          start: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              DeadlineBadge(kind: kind),
              const SizedBox(height: AppSpacing.xxs),
              Text(product.name, style: AppTextStyles.bodyStrong),
              Text(
                [?product.merchant, '$what $day'].join(' · '),
                style: AppTextStyles.bodyS.copyWith(color: AppColors.textMuted),
              ),
            ],
          ),
          end: Text(
            daysLeftLabel(product.daysLeft),
            style: AppTextStyles.titleS.copyWith(color: kind.foreground),
          ),
        ),
      ),
    );
  }
}

class _BudgetRow extends StatelessWidget {
  const _BudgetRow({
    required this.budget,
    required this.first,
    required this.onTap,
  });

  final BudgetUsage budget;
  final bool first;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final over = budget.state == BudgetState.over;
    final color = over ? AppColors.danger : AppColors.warning;
    final soft = over ? AppColors.dangerSoft : AppColors.warningSoft;
    return InkWell(
      key: Key('home_budget_${budget.category.key}'),
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.symmetric(vertical: AppSpacing.m),
        decoration: BoxDecoration(
          border: first
              ? null
              : const Border(top: BorderSide(color: AppColors.border)),
        ),
        child: Column(
          children: [
            SplitRow(
              start: Text(
                '${budget.category.label} bütçesi',
                style: AppTextStyles.bodyStrong,
              ),
              end: Text(
                '${budgetPctLabel(budget.pct)} · '
                '${formatMoneyWholeTl(budget.spentMinor).replaceAll(' TL', '')}'
                ' / ${formatMoneyWholeTl(budget.limitMinor)}',
                style: AppTextStyles.bodyS.copyWith(color: color),
              ),
            ),
            const SizedBox(height: AppSpacing.s),
            ProgressTrack(
              fraction: budget.pct / 100,
              color: color,
              background: soft,
              height: AppSizes.budgetTrack,
              radius: AppRadius.xs,
            ),
          ],
        ),
      ),
    );
  }
}

/// "Bu ay ödenecekler": the installment payments of the month and the next six months. These
/// are payments, never spending.
class PaymentsDueCard extends ConsumerStatefulWidget {
  const PaymentsDueCard({
    super.key,
    required this.data,
    required this.today,
    required this.onPayment,
  });

  final HomeData data;
  final DateTime today;
  final ValueChanged<DuePayment> onPayment;

  @override
  ConsumerState<PaymentsDueCard> createState() => _PaymentsDueCardState();
}

class _PaymentsDueCardState extends ConsumerState<PaymentsDueCard> {
  /// The month whose payments are listed when a bar was tapped; null = the home month.
  DateTime? _chosen;

  @override
  void didUpdateWidget(PaymentsDueCard old) {
    super.didUpdateWidget(old);
    // Another month was chosen at the top: the card follows it again.
    if (!isSameMonth(old.data.month, widget.data.month)) _chosen = null;
  }

  @override
  Widget build(BuildContext context) {
    final data = widget.data;
    final month = _chosen ?? data.month;
    final other = isSameMonth(month, data.month)
        ? null
        : ref.watch(paymentsOfMonthProvider(month));
    final shown = other == null ? data : other.value;
    final payments = shown?.duePayments ?? const <DuePayment>[];
    final title = isSameMonth(month, widget.today)
        ? 'Bu ay ödenecekler'
        : '${formatMonthTr(month)} ödemeleri';
    return HomeCard(
      key: const Key('home_due'),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SplitRow(
            start: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(title, style: AppTextStyles.titleM),
                const SizedBox(height: AppSpacing.xxxs),
                Text(
                  shown == null
                      ? (other!.hasError
                            ? 'Ödemeler yüklenemedi'
                            : 'Yükleniyor…')
                      : payments.isEmpty
                      ? 'Taksit yok'
                      : '${payments.length} taksit',
                  style: AppTextStyles.bodyS.copyWith(
                    color: AppColors.textMuted,
                  ),
                ),
              ],
            ),
            end: shown == null
                ? const SizedBox.shrink()
                : Text(
                    formatMoneyTl(shown.dueTotalMinor),
                    key: const Key('home_due_total'),
                    style: AppTextStyles.titleM.copyWith(
                      color: AppColors.primary,
                    ),
                  ),
          ),
          for (final payment in payments) ...[
            const SizedBox(height: AppSpacing.m),
            _PaymentRow(
              payment: payment,
              onTap: () => widget.onPayment(payment),
            ),
          ],
          const SizedBox(height: AppSpacing.m),
          _NextMonths(
            months: data.nextMonths,
            selected: month,
            onSelected: (value) => setState(() => _chosen = value),
          ),
        ],
      ),
    );
  }
}

class _PaymentRow extends StatelessWidget {
  const _PaymentRow({required this.payment, required this.onTap});

  final DuePayment payment;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final initial = payment.merchant.trim().isEmpty
        ? '?'
        : payment.merchant.trim().characters.first.toUpperCase();
    final what = payment.category?.label ?? 'Taksit';
    return InkWell(
      key: Key('home_due_${payment.transactionId}_${payment.seq}'),
      onTap: onTap,
      child: Row(
        children: [
          Container(
            width: AppSizes.paymentAvatar,
            height: AppSizes.paymentAvatar,
            alignment: Alignment.center,
            decoration: BoxDecoration(
              color: AppColors.primarySoft,
              borderRadius: AppRadius.circular(AppRadius.thumbnail),
            ),
            child: Text(
              initial,
              style: AppTextStyles.label.copyWith(color: AppColors.primary),
            ),
          ),
          const SizedBox(width: AppSpacing.m),
          Expanded(
            child: SplitRow(
              start: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    payment.merchant,
                    style: AppTextStyles.bodyStrong,
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                  ),
                  Text(
                    '$what · ${payment.seq}/${payment.count}'
                    '${payment.isEstimated ? ' · tahmini' : ''}',
                    style: AppTextStyles.bodyS.copyWith(
                      color: AppColors.textMuted,
                    ),
                  ),
                ],
              ),
              end: Text(
                formatMoneyTl(payment.amountMinor),
                style: AppTextStyles.bodyStrong,
              ),
            ),
          ),
        ],
      ),
    );
  }
}

/// "Önümüzdeki aylar": six bars, the listed month dark, the others light. Tapping a month lists
/// its payments above (owner request 2026-12-12).
class _NextMonths extends StatelessWidget {
  const _NextMonths({
    required this.months,
    required this.selected,
    required this.onSelected,
  });

  final List<MonthTotal> months;
  final DateTime selected;
  final ValueChanged<DateTime> onSelected;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.only(top: AppSpacing.s),
      decoration: const BoxDecoration(
        border: Border(top: BorderSide(color: AppColors.border)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Önümüzdeki aylar',
            style: AppTextStyles.label.copyWith(color: AppColors.textMuted),
          ),
          const SizedBox(height: AppSpacing.s),
          LabeledBars(
            keyPrefix: 'home_chart_bar_',
            barWidth: AppSizes.chartBarWidth,
            highlightLabels: true,
            bars: [
              for (final m in months)
                LabeledBar(
                  label: formatMonthShortTr(m.month),
                  value: m.totalMinor,
                  tooltip: formatMoneyTl(m.totalMinor),
                ),
            ],
            isHighlighted: (i) => isSameMonth(months[i].month, selected),
            onTap: (i) => onSelected(months[i].month),
          ),
        ],
      ),
    );
  }
}

/// The months as a strip to swipe through (owner request 2026-12-04: instead of the month sheet).
/// The chosen month is dark and kept in the middle; tapping another month chooses it. From
/// [first] to [last], oldest on the left.
class MonthStrip extends StatefulWidget {
  const MonthStrip({
    super.key,
    required this.selected,
    required this.first,
    required this.last,
    required this.onSelected,
  });

  final DateTime selected;
  final DateTime first;
  final DateTime last;
  final ValueChanged<DateTime> onSelected;

  @override
  State<MonthStrip> createState() => _MonthStripState();
}

class _MonthStripState extends State<MonthStrip> {
  final _controller = ScrollController();

  int get _count =>
      (widget.last.year - widget.first.year) * 12 +
      widget.last.month -
      widget.first.month +
      1;

  DateTime _monthAt(int index) =>
      DateTime(widget.first.year, widget.first.month + index);

  int _indexOf(DateTime month) =>
      (month.year - widget.first.year) * 12 + month.month - widget.first.month;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback(
      (_) => _center(animate: false),
    );
  }

  @override
  void didUpdateWidget(MonthStrip old) {
    super.didUpdateWidget(old);
    if (!isSameMonth(old.selected, widget.selected)) {
      WidgetsBinding.instance.addPostFrameCallback(
        (_) => _center(animate: true),
      );
    }
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  /// The width of one month: grows with the system font (owner report 2026-12-13).
  double _itemWidth = AppSizes.monthStripItem;

  void _center({required bool animate}) {
    if (!mounted || !_controller.hasClients) return;
    final position = _controller.position;
    final target =
        (_indexOf(widget.selected) * _itemWidth -
                (position.viewportDimension - _itemWidth) / 2)
            .clamp(0.0, position.maxScrollExtent);
    if (animate) {
      _controller.animateTo(
        target,
        duration: const Duration(milliseconds: 250),
        curve: Curves.easeOut,
      );
    } else {
      _controller.jumpTo(target);
    }
  }

  @override
  Widget build(BuildContext context) {
    _itemWidth = MediaQuery.textScalerOf(context)
        .scale(AppSizes.monthStripItem)
        .clamp(AppSizes.monthStripItem, AppSizes.monthStripItemMax);
    // A scroll view around a row (not a list with a fixed height): the strip is as tall as
    // its text needs.
    return SingleChildScrollView(
      key: const Key('home_month_strip'),
      controller: _controller,
      scrollDirection: Axis.horizontal,
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          for (var index = 0; index < _count; index++)
            SizedBox(width: _itemWidth, child: _month(_monthAt(index))),
        ],
      ),
    );
  }

  Widget _month(DateTime month) {
    final selected = isSameMonth(month, widget.selected);
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: AppSpacing.xxs),
      child: Material(
        color: selected ? AppColors.primary : AppColors.surface,
        borderRadius: AppRadius.control,
        child: InkWell(
          key: Key('month_${monthToApi(month)}'),
          borderRadius: AppRadius.control,
          onTap: selected ? null : () => widget.onSelected(month),
          child: ConstrainedBox(
            constraints: const BoxConstraints(
              minHeight: AppSizes.monthStripHeight,
            ),
            child: Padding(
              padding: const EdgeInsets.symmetric(vertical: AppSpacing.xs),
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Text(
                    formatMonthShortTr(month),
                    style: AppTextStyles.label.copyWith(
                      color: selected ? AppColors.onPrimary : AppColors.text,
                    ),
                  ),
                  Text(
                    '${month.year}',
                    style: AppTextStyles.caption.copyWith(
                      color: selected
                          ? AppColors.onPrimary
                          : AppColors.textSubtle,
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
