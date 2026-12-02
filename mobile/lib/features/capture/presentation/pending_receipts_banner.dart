import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/theme/app_dimens.dart';
import '../../../core/theme/app_text_styles.dart';
import '../data/pending_receipts_provider.dart';

/// "Tamamlanmamış fiş": shown above the purchase list while a receipt the server read was never
/// saved or dropped (the app was closed or killed during the review). Tapping it opens the review
/// again from what the server kept.
class PendingReceiptsBanner extends ConsumerWidget {
  const PendingReceiptsBanner({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final pending = ref.watch(pendingReceiptsProvider).value ?? const [];
    if (pending.isEmpty) return const SizedBox.shrink();
    final newest = pending.first;
    final text = pending.length == 1
        ? 'Tamamlanmamış fiş: ${newest.label}'
        : '${pending.length} tamamlanmamış fiş var';
    return Padding(
      padding: const EdgeInsets.only(
        left: AppSpacing.screenH,
        right: AppSpacing.screenH,
        bottom: AppSpacing.s,
      ),
      child: Material(
        color: AppColors.warningSoft,
        borderRadius: AppRadius.control,
        child: InkWell(
          key: const Key('pending_receipts_banner'),
          borderRadius: AppRadius.control,
          onTap: () => context.push('/capture/review', extra: newest),
          child: Padding(
            padding: const EdgeInsets.all(AppSpacing.m),
            child: Row(
              children: [
                const Icon(
                  Icons.receipt_long_outlined,
                  size: AppSizes.iconS,
                  color: AppColors.warning,
                ),
                const SizedBox(width: AppSpacing.s),
                Expanded(
                  child: Text(
                    text,
                    style: AppTextStyles.bodyS.copyWith(
                      color: AppColors.warning,
                    ),
                  ),
                ),
                Text(
                  'Devam et',
                  style: AppTextStyles.bodyS.copyWith(color: AppColors.warning),
                ),
                const Icon(
                  Icons.chevron_right,
                  size: AppSizes.iconS,
                  color: AppColors.warning,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
