import 'package:flutter_test/flutter_test.dart';
import 'package:receiptbox/features/transactions/domain/purchase_models.dart';

void main() {
  // Real-data finding 2026-12-04: quantities and unit prices were dropped at the review.
  test('a weighed item shows the printed quantity and unit price', () {
    expect(lineQuantityLabel('3.349', 4999), '3,349 × 49,99 TL');
    expect(lineQuantityLabel('0.425', 5995), '0,425 × 59,95 TL');
  });

  test('a whole number of pieces is shown without decimals', () {
    expect(lineQuantityLabel('2.000', 4500), '2 × 45,00 TL');
    expect(lineQuantityLabel('2', null), '2 adet');
  });

  test('one piece without a unit price says nothing', () {
    expect(lineQuantityLabel('1.000', null), isNull);
    expect(lineQuantityLabel(null, null), isNull);
    expect(lineQuantityLabel('null', null), isNull);
  });

  test('the quantity and unit price are sent when saving', () {
    const line = LineInput(
      name: 'BROKOLI',
      totalMinor: 5531,
      quantity: '1.383',
      unitPriceMinor: 3999,
    );
    expect(line.toJson(), {
      'name_raw': 'BROKOLI',
      'total_price_minor': 5531,
      'quantity': '1.383',
      'unit_price_minor': 3999,
    });
    expect(const LineInput(name: 'X', totalMinor: 100).toJson(), {
      'name_raw': 'X',
      'total_price_minor': 100,
    });
  });
}
