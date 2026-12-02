import '../../../core/utils/money_format.dart';
import 'extraction_result.dart';

/// A receipt the server read but the user never saved or dropped (the app was closed or killed
/// during the review). It waits as a `PENDING_REVIEW` observation; [raw] is the server's answer,
/// from which the review screen is rebuilt ("Tamamlanmamış fiş").
class PendingReceipt {
  const PendingReceipt({
    required this.id,
    required this.merchant,
    required this.totalMinor,
    required this.raw,
  });

  final String id;
  final String? merchant;
  final int? totalMinor;

  /// The `GET /observations` row as it came.
  final Map<String, dynamic> raw;

  bool get usedQr => raw['source'] == 'EINVOICE_QR';

  /// The merchant is the short name the server proposed ("Boyner") when there is one, else the
  /// name as printed on the receipt.
  factory PendingReceipt.fromJson(Map<String, dynamic> json) {
    final suggestions = json['suggestions'] as Map<String, dynamic>?;
    final merchant = suggestions?['merchant'] as Map<String, dynamic>?;
    return PendingReceipt(
      id: json['id'] as String,
      merchant:
          (merchant?['canonical_name'] as String?) ??
          json['merchant_raw'] as String?,
      totalMinor: json['amount_minor'] as int?,
      raw: json,
    );
  }

  /// Only receipts and e-invoices that carry a reading (a bank row has none).
  static bool isResumable(Map<String, dynamic> json) =>
      (json['source'] == 'RECEIPT' || json['source'] == 'EINVOICE_QR') &&
      json['extraction'] != null &&
      json['suggestions'] != null;

  /// The review screen's input, rebuilt from the stored reading. The stored row names the
  /// observation `id`; the live answer of the extract endpoint names it `observation_id`.
  ExtractionResult toExtraction() =>
      ExtractionResult.fromJson({...raw, 'observation_id': id}, usedQr: usedQr);

  String get label {
    final name = (merchant == null || merchant!.trim().isEmpty)
        ? 'Fiş'
        : merchant!.trim();
    return totalMinor == null ? name : '$name · ${formatMoneyTl(totalMinor!)}';
  }
}
