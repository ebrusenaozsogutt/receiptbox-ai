// The data and the screens of the layout stress test (owner report 2026-12-13, DECISIONS P-120):
// long merchant names, large amounts, a budget far over its limit, a flagged item list.
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:receiptbox/features/analytics/domain/analytics_models.dart';
import 'package:receiptbox/features/capture/domain/pending_receipt.dart';
import 'package:receiptbox/features/home/presentation/home_screen.dart';
import 'package:receiptbox/features/transactions/domain/purchase_models.dart';
import 'package:receiptbox/features/transactions/domain/spending_category.dart';

import 'fakes.dart';
import 'product_fakes.dart';

final _november = DateTime(2026, 11);

const _longMerchant = 'KAJUNCO MERAM LOKANTA GIDA SANAYİ VE TİCARET LTD. ŞTİ.';

HomeData stressHome() => HomeData(
  month: _november,
  spending: SpendingSummary(
    month: _november,
    totalMinor: 2465175,
    previousMonth: DateTime(2026, 10),
    previousTotalMinor: 30000,
    changeMinor: 2435175,
    changePct: 8117.2,
    byCategory: const [
      CategoryAmount(category: SpendingCategory.grocery, totalMinor: 533620),
      CategoryAmount(category: SpendingCategory.fuel, totalMinor: 890050),
      CategoryAmount(category: SpendingCategory.clothing, totalMinor: 599999),
      CategoryAmount(category: SpendingCategory.bills, totalMinor: 380006),
      CategoryAmount(category: SpendingCategory.other, totalMinor: 61500),
    ],
  ),
  attention: const [
    AttentionItem(
      type: AttentionType.budget,
      budget: BudgetUsage(
        category: SpendingCategory.grocery,
        limitMinor: 20000,
        spentMinor: 533620,
        pct: 2668,
        state: BudgetState.over,
      ),
    ),
  ],
  dueTotalMinor: 149999,
  duePayments: const [
    DuePayment(
      transactionId: 'tx-1',
      merchant: _longMerchant,
      category: SpendingCategory.clothing,
      seq: 4,
      count: 12,
      amountMinor: 1149999,
      isEstimated: true,
    ),
  ],
  nextMonths: [
    for (var i = 0; i < 6; i++)
      MonthTotal(month: DateTime(2026, 11 + i), totalMinor: 149999 * (i + 1)),
  ],
);

void seedStress(TestApp app) {
  app.analytics
    ..homes[_november] = stressHome()
    ..budgetAnswer = const [
      BudgetUsage(
        category: SpendingCategory.grocery,
        limitMinor: 20000,
        spentMinor: 533620,
        pct: 2668,
        state: BudgetState.over,
      ),
      BudgetUsage(
        category: SpendingCategory.foodDrink,
        limitMinor: 20000,
        spentMinor: 61500,
        pct: 307,
        state: BudgetState.over,
      ),
      BudgetUsage(
        category: SpendingCategory.bills,
        limitMinor: 500000,
        spentMinor: 410000,
        pct: 82,
        state: BudgetState.warning,
      ),
    ]
    ..byCategory = const SpendingGroups(
      totalMinor: 2465175,
      groups: [
        SpendingGroup(key: 'FUEL', label: 'Yakıt', totalMinor: 890050),
        SpendingGroup(key: 'BILLS', label: 'Fatura', totalMinor: 380006),
      ],
    )
    ..byMerchant = const SpendingGroups(
      totalMinor: 2465175,
      groups: [
        SpendingGroup(
          key: _longMerchant,
          label: _longMerchant,
          totalMinor: 1386685,
        ),
      ],
    )
    ..byTime = {
      'week': const SpendingGroups(
        totalMinor: 2465175,
        groups: [
          SpendingGroup(key: 'w1', label: '2026-11-02', totalMinor: 1386685),
          SpendingGroup(key: 'w2', label: '2026-11-09', totalMinor: 1078490),
        ],
      ),
    }
    ..comparison = const Comparison(
      aTotalMinor: 2465175,
      bTotalMinor: 30000,
      deltaMinor: 2435175,
      deltaPct: 8117.2,
      topCategories: [
        CategoryChange(
          category: SpendingCategory.fuel,
          aMinor: 890050,
          bMinor: 0,
          deltaMinor: 890050,
        ),
      ],
    );
  app.transactions
    ..add(
      id: 'tx-1',
      merchant: _longMerchant,
      category: SpendingCategory.foodDrink,
      totalMinor: 599999,
      lines: const [
        ReceiptLine(
          name: 'SVL, ANI MICH MICH KAKAOLU PASTA DILIMI',
          quantity: '3,349',
          totalMinor: 1299000,
          unitPriceMinor: 49999,
        ),
      ],
    )
    ..add(
      id: 'tx-2',
      merchant: 'Enerya Konya Gaz Dağıtım A.Ş.',
      category: SpendingCategory.bills,
      totalMinor: 380006,
    );
  app.products.products.add(
    fakeProduct(name: 'Samsung 65" QLED Smart TV QE65Q80C Siyah'),
  );
}

/// A receipt left in review: two items, the item list flagged (KONTROL ET), a difference.
PendingReceipt stressPending() => PendingReceipt.fromJson({
  'id': 'obs-7',
  'source': 'RECEIPT',
  'status': 'PENDING_REVIEW',
  'merchant_raw': 'SOGUTLU GROSS',
  'amount_minor': 81945,
  'created_at': '2026-12-01T08:29:00Z',
  'extraction': {
    'merchant_raw': 'SOGUTLU GROSS',
    'date': '2026-12-03',
    'time': '20:43:00',
    'total': '819.45',
    'items': [
      {
        'name_raw': 'VS.POHACA',
        'quantity': '5',
        'unit_price': '16.00',
        'total_price': '80.00',
      },
      {
        'name_raw': 'SVL, ANI MICH MICH KAKAOLU',
        'quantity': null,
        'unit_price': null,
        'total_price': '89.95',
      },
    ],
  },
  'suggestions': {
    'merchant': {'match': 'NEW', 'canonical_name': 'Söğütlü Gross'},
    'category': {'key': 'GROCERY', 'source': 'LLM'},
  },
  'confidence': {
    'merchant': 'HIGH',
    'date': 'HIGH',
    'total': 'HIGH',
    'items': 'LOW',
  },
});

/// The main screens and how to reach them from Home. `push` is not awaited: its future completes
/// only when the screen is closed again.
final stressScreens = <String, void Function(GoRouter router)>{
  'Ana Sayfa': (router) {},
  'Harcamalar': (router) => router.go('/transactions'),
  'Harcama detayı': (router) => router.push('/transactions/tx-1'),
  'Analiz': (router) => router.push('/analytics'),
  'Bütçeler': (router) => router.push('/budgets'),
  'Fişi kontrol et': (router) =>
      router.push('/capture/review', extra: stressPending()),
  'Ürünler': (router) => router.go('/products'),
  'Ürün detayı': (router) => router.push('/products/p-1'),
  'Asistan': (router) => router.go('/assistant'),
  'Ayarlar': (router) => router.push('/settings'),
  'Elle harcama': (router) => router.push('/transactions/new'),
  'Ürün ekle': (router) => router.push('/products/new'),
  'Taksitler': (router) => router.push('/installments'),
};

Future<void> openStressScreen(WidgetTester tester, String screen) async {
  final app = await TestApp.signedIn();
  app.now = DateTime(2026, 11, 20, 12);
  seedStress(app);
  // Without the app's font cap: the layouts themselves must hold at x2.0.
  await tester.pumpWidget(app.app(maxTextScale: double.infinity));
  await tester.pumpAndSettle();
  final router = GoRouter.of(tester.element(find.byType(HomeScreen)));
  stressScreens[screen]!(router);
  await tester.pumpAndSettle();
}
