import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/networking/api_error.dart';
import '../../../core/theme/app_dimens.dart';
import '../../../core/widgets/error_view.dart';
import '../../../core/widgets/loading_view.dart';
import '../../analytics/data/analytics_providers.dart';
import '../../analytics/domain/analytics_models.dart';
import '../../auth/presentation/auth_controller.dart';
import 'home_widgets.dart';

/// "Ana Sayfa" (Figma "01 · Ana Sayfa"). The order is fixed (spec 11.1): spending at the top,
/// then what needs attention, then the installment payments due at the bottom. Every number
/// comes from the backend's SQL; payments are never part of the spending.
class HomeScreen extends ConsumerStatefulWidget {
  const HomeScreen({super.key});

  @override
  ConsumerState<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends ConsumerState<HomeScreen> {
  final _attentionKey = GlobalKey();

  /// The bell: notifications arrive with P13; until then it shows what needs attention.
  void _showAttention() {
    final target = _attentionKey.currentContext;
    if (target != null) {
      Scrollable.ensureVisible(
        target,
        duration: const Duration(milliseconds: 300),
        curve: Curves.easeOut,
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final month = ref.watch(homeMonthProvider);
    final home = ref.watch(homeDataProvider);
    final today = ref.watch(analyticsClockProvider)();
    return SafeArea(
      child: RefreshIndicator(
        onRefresh: () => ref.refresh(homeDataProvider.future),
        child: ListView(
          key: const Key('home_list'),
          padding: const EdgeInsets.fromLTRB(
            AppSpacing.screenH,
            AppSpacing.m,
            AppSpacing.screenH,
            AppSpacing.xxl,
          ),
          children: [
            HomeHeader(
              name: ref.watch(authProvider).user?.displayName,
              month: month,
              onBell: _showAttention,
            ),
            const SizedBox(height: AppSpacing.m),
            MonthStrip(
              selected: month,
              first: DateTime(today.year - 2, today.month),
              last: DateTime(today.year, today.month + 12),
              onSelected: ref.read(homeMonthProvider.notifier).set,
            ),
            const SizedBox(height: AppSpacing.l),
            ...home.when(
              loading: () => const [
                SizedBox(
                  height: AppSizes.resultTextMaxHeight,
                  child: LoadingView(),
                ),
              ],
              error: (error, _) => [
                ErrorView(
                  message: error is ApiError
                      ? error.message
                      : 'Ana sayfa yüklenemedi.',
                  onRetry: () => ref.invalidate(homeDataProvider),
                ),
              ],
              data: (data) => _sections(data, today),
            ),
          ],
        ),
      ),
    );
  }

  List<Widget> _sections(HomeData data, DateTime today) => [
    SpendingHero(spending: data.spending, today: today),
    const SizedBox(height: AppSpacing.xl),
    CategoryBreakdown(
      categories: data.spending.byCategory,
      onAll: () => context.push('/analytics'),
    ),
    const SizedBox(height: AppSpacing.xl),
    KeyedSubtree(
      key: _attentionKey,
      child: AttentionSection(
        items: data.attention,
        onBudget: () => context.push('/budgets'),
        onProduct: (id) => context.push('/products/$id'),
      ),
    ),
    const SizedBox(height: AppSpacing.xl),
    PaymentsDueCard(
      data: data,
      today: today,
      onPayment: (payment) =>
          context.push('/transactions/${payment.transactionId}'),
    ),
  ];
}
