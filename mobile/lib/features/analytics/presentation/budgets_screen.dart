import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/networking/api_error.dart';
import '../../../core/theme/app_colors.dart';
import '../../../core/theme/app_dimens.dart';
import '../../../core/theme/app_text_styles.dart';
import '../../../core/utils/money_format.dart';
import '../../../core/widgets/error_view.dart';
import '../../../core/widgets/loading_view.dart';
import '../../../core/widgets/split_row.dart';
import '../../capture/presentation/review/review_widgets.dart' show CategoryDot;
import '../../home/presentation/home_widgets.dart';
import '../../transactions/domain/spending_category.dart';
import '../data/analytics_api.dart';
import '../data/analytics_providers.dart';
import '../domain/analytics_models.dart';

/// "Bütçeler": a monthly limit per category, measured on the spending view of this month (net
/// of refunds; installment payments do not count). From 80 % the bar turns orange, from 100 %
/// red; the home screen lists those under "Dikkat gerektirenler". No Figma frame: tokens only.
/// Redesigned 2026-12-13 (owner report, P-120): a card per budget, the categories without one
/// as a compact "Bütçe ekle" section below.
class BudgetsScreen extends ConsumerWidget {
  const BudgetsScreen({super.key});

  Future<void> _edit(
    BuildContext context,
    WidgetRef ref,
    SpendingCategory category,
    BudgetUsage? current,
  ) async {
    final result = await showDialog<_EditResult>(
      context: context,
      builder: (_) => _LimitDialog(category: category, current: current),
    );
    if (result == null || !context.mounted) return;
    final messenger = ScaffoldMessenger.of(context);
    final api = ref.read(analyticsApiProvider);
    try {
      if (result.delete) {
        await api.deleteBudget(category);
      } else {
        await api.putBudget(category, result.limitMinor!);
      }
      ref
        ..invalidate(budgetListProvider)
        ..invalidate(homeDataProvider);
      messenger.showSnackBar(
        SnackBar(
          content: Text(
            result.delete
                ? '${category.label} bütçesi silindi.'
                : '${category.label} bütçesi kaydedildi.',
          ),
        ),
      );
    } on ApiError catch (error) {
      messenger.showSnackBar(SnackBar(content: Text(error.message)));
    }
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final budgets = ref.watch(budgetListProvider);
    return Scaffold(
      backgroundColor: AppColors.bg,
      appBar: AppBar(title: const Text('Bütçeler')),
      body: SafeArea(
        child: budgets.when(
          loading: () => const LoadingView(),
          error: (error, _) => ErrorView(
            message: error is ApiError
                ? error.message
                : 'Bütçeler yüklenemedi.',
            onRetry: () => ref.invalidate(budgetListProvider),
          ),
          data: (items) {
            final byCategory = {for (final b in items) b.category: b};
            final withBudget = [
              for (final c in SpendingCategory.values)
                if (byCategory[c] != null) byCategory[c]!,
            ];
            final withoutBudget = [
              for (final c in SpendingCategory.values)
                if (byCategory[c] == null) c,
            ];
            return ListView(
              key: const Key('budgets_list'),
              padding: const EdgeInsets.all(AppSpacing.screenH),
              children: [
                Text(
                  'Bu ayın harcaması kategori limitleriyle karşılaştırılır. '
                  'Taksit ödemeleri sayılmaz.',
                  style: AppTextStyles.bodyS.copyWith(
                    color: AppColors.textMuted,
                  ),
                ),
                for (final budget in withBudget) ...[
                  const SizedBox(height: AppSpacing.m),
                  BudgetCard(
                    budget: budget,
                    onTap: () => _edit(context, ref, budget.category, budget),
                  ),
                ],
                if (withoutBudget.isNotEmpty) ...[
                  const SizedBox(height: AppSpacing.xl),
                  Text('Bütçe ekle', style: AppTextStyles.titleS),
                  const SizedBox(height: AppSpacing.xxs),
                  Text(
                    'Limit koymak istediğin kategoriye dokun.',
                    style: AppTextStyles.bodyS.copyWith(
                      color: AppColors.textMuted,
                    ),
                  ),
                  const SizedBox(height: AppSpacing.s),
                  Wrap(
                    key: const Key('budgets_add_section'),
                    spacing: AppSpacing.s,
                    runSpacing: AppSpacing.s,
                    children: [
                      for (final category in withoutBudget)
                        _AddBudgetChip(
                          category: category,
                          onTap: () => _edit(context, ref, category, null),
                        ),
                    ],
                  ),
                ],
              ],
            );
          },
        ),
      ),
    );
  }
}

/// One category with a budget (owner request 2026-12-13): dot, name and the share used on the
/// first line, "spent / limit" and the bar below, and how much it is over when it is.
class BudgetCard extends StatelessWidget {
  const BudgetCard({super.key, required this.budget, required this.onTap});

  final BudgetUsage budget;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final b = budget;
    final color = switch (b.state) {
      BudgetState.over => AppColors.danger,
      BudgetState.warning => AppColors.warning,
      BudgetState.ok => AppColors.primary,
    };
    final soft = switch (b.state) {
      BudgetState.over => AppColors.dangerSoft,
      BudgetState.warning => AppColors.warningSoft,
      BudgetState.ok => AppColors.primarySoft,
    };
    return Material(
      color: AppColors.surface,
      shape: RoundedRectangleBorder(
        borderRadius: AppRadius.card,
        side: const BorderSide(color: AppColors.border),
      ),
      child: InkWell(
        key: Key('budget_${b.category.key}'),
        customBorder: RoundedRectangleBorder(borderRadius: AppRadius.card),
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.l),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              SplitRow(
                start: Row(
                  children: [
                    CategoryDot(color: b.category.color),
                    const SizedBox(width: AppSpacing.s),
                    Expanded(
                      child: Text(
                        b.category.label,
                        style: AppTextStyles.bodyStrong,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                      ),
                    ),
                  ],
                ),
                end: Container(
                  key: Key('budget_pct_${b.category.key}'),
                  padding: const EdgeInsets.symmetric(
                    horizontal: AppSpacing.s,
                    vertical: AppSpacing.badgeV,
                  ),
                  decoration: BoxDecoration(
                    color: soft,
                    borderRadius: AppRadius.circular(AppRadius.pill),
                  ),
                  child: Text(
                    budgetPctLabel(b.pct),
                    style: AppTextStyles.label.copyWith(color: color),
                  ),
                ),
              ),
              const SizedBox(height: AppSpacing.s),
              Text(
                // A no-break space keeps "TL" with its number; the line may only break at "/".
                '${_unbroken(b.spentMinor)} / ${_unbroken(b.limitMinor)}',
                key: Key('budget_amounts_${b.category.key}'),
                style: AppTextStyles.body,
              ),
              const SizedBox(height: AppSpacing.s),
              ProgressTrack(
                fraction: b.pct / 100,
                color: color,
                background: soft,
                height: AppSizes.budgetTrack,
                radius: AppRadius.xs,
              ),
              if (b.overMinor > 0) ...[
                const SizedBox(height: AppSpacing.xs),
                Text(
                  '${formatMoneyTl(b.overMinor)} aşıldı',
                  key: Key('budget_over_${b.category.key}'),
                  style: AppTextStyles.label.copyWith(color: AppColors.danger),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

/// A category without a budget, in the compact "Bütçe ekle" section.
class _AddBudgetChip extends StatelessWidget {
  const _AddBudgetChip({required this.category, required this.onTap});

  final SpendingCategory category;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Material(
      color: AppColors.surface,
      shape: RoundedRectangleBorder(
        borderRadius: AppRadius.circular(AppRadius.pill),
        side: const BorderSide(color: AppColors.border),
      ),
      child: InkWell(
        key: Key('budget_${category.key}'),
        customBorder: const StadiumBorder(),
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.symmetric(
            horizontal: AppSpacing.m,
            vertical: AppSpacing.s,
          ),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              CategoryDot(color: category.color),
              const SizedBox(width: AppSpacing.xs),
              Flexible(
                child: Text(
                  category.label,
                  style: AppTextStyles.label,
                  overflow: TextOverflow.ellipsis,
                ),
              ),
              const SizedBox(width: AppSpacing.xxs),
              const Icon(
                Icons.add,
                size: AppSizes.iconS,
                color: AppColors.primary,
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _EditResult {
  const _EditResult.save(this.limitMinor) : delete = false;
  const _EditResult.delete() : limitMinor = null, delete = true;

  final int? limitMinor;
  final bool delete;
}

class _LimitDialog extends StatefulWidget {
  const _LimitDialog({required this.category, required this.current});

  final SpendingCategory category;
  final BudgetUsage? current;

  @override
  State<_LimitDialog> createState() => _LimitDialogState();
}

class _LimitDialogState extends State<_LimitDialog> {
  late final _controller = TextEditingController(
    text: widget.current == null
        ? ''
        : formatMoneyMinor(widget.current!.limitMinor),
  );
  int? _value;

  @override
  void initState() {
    super.initState();
    _value = parseMoneyToMinor(_controller.text);
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final valid = _value != null && _value! > 0;
    return AlertDialog(
      title: Text('${widget.category.label} bütçesi'),
      content: TextField(
        key: const Key('budget_limit_field'),
        controller: _controller,
        autofocus: true,
        keyboardType: const TextInputType.numberWithOptions(decimal: true),
        decoration: const InputDecoration(
          labelText: 'Aylık limit',
          suffixText: 'TL',
        ),
        onChanged: (text) => setState(() => _value = parseMoneyToMinor(text)),
      ),
      actions: [
        if (widget.current != null)
          TextButton(
            key: const Key('budget_delete'),
            onPressed: () =>
                Navigator.of(context).pop(const _EditResult.delete()),
            child: const Text('Sil'),
          ),
        TextButton(
          onPressed: () => Navigator.of(context).pop(),
          child: const Text('Vazgeç'),
        ),
        TextButton(
          key: const Key('budget_save'),
          onPressed: valid
              ? () => Navigator.of(context).pop(_EditResult.save(_value!))
              : null,
          child: const Text('Kaydet'),
        ),
      ],
    );
  }
}

String _unbroken(int minor) => formatMoneyTl(minor).replaceAll(' ', '\u00A0');
