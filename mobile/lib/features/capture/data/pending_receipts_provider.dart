import 'package:riverpod_annotation/riverpod_annotation.dart';

import '../../matching/data/matching_providers.dart';
import '../../transactions/data/transactions_api.dart';
import '../domain/pending_receipt.dart';

part 'pending_receipts_provider.g.dart';

/// Receipts the server read that were never saved or dropped (the app was closed or killed
/// during the review), newest first. A receipt that waits for a match answer ("Birleştirilsin
/// mi?") is not listed here: the match banner owns it. Invalidate after a review starts, ends or
/// is dropped.
@riverpod
Future<List<PendingReceipt>> pendingReceipts(Ref ref) async {
  final receipts = await ref.watch(transactionsApiProvider).pendingReceipts();
  final waitingForAnswer = <String>{
    for (final suggestion in await ref.watch(pendingMatchesProvider.future))
      suggestion.observation.id,
  };
  return [
    for (final receipt in receipts)
      if (!waitingForAnswer.contains(receipt.id)) receipt,
  ];
}
