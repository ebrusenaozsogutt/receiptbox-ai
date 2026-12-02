import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import '../../support/fakes.dart';
import '../../support/settings_helpers.dart';

Future<TestApp> _openSettings(WidgetTester tester, {TestApp? app}) async {
  final testApp = app ?? await TestApp.signedIn();
  await tester.pumpWidget(testApp.app());
  await tester.pumpAndSettle();
  await tester.tap(find.byTooltip('Ayarlar'));
  await tester.pumpAndSettle();
  return testApp;
}

final _keepImagesSwitchFinder = find.descendant(
  of: find.byKey(const Key('keep_images_switch')),
  matching: find.byType(Switch),
);

Switch _receiptSwitch(WidgetTester tester) =>
    tester.widget<Switch>(_keepImagesSwitchFinder);

void main() {
  testWidgets('shows the account e-mail and the sections', (tester) async {
    await _openSettings(tester);

    expect(find.text('ebru@example.com'), findsOneWidget);
    expect(find.text('HESAP'), findsOneWidget);
    expect(find.text('GİZLİLİK'), findsOneWidget);
    await scrollSettingsTo(tester, find.text('BİLDİRİMLER'));
    expect(find.text('BİLDİRİMLER'), findsOneWidget);
    await scrollSettingsTo(tester, find.text('Hesabı sil'));
    expect(find.text('BAĞLANTI'), findsOneWidget);
    expect(find.text('Çıkış yap'), findsOneWidget);
    expect(find.text('Hesabı sil'), findsOneWidget);
  });

  group('"Adın"', () {
    testWidgets('shows the name, can change it and remove it', (tester) async {
      final app = await TestApp.signedIn();
      app.api.serverDisplayName = 'Ebru';
      await _openSettings(tester, app: app);
      expect(find.text('Ebru'), findsOneWidget);

      await tester.tap(find.byKey(const Key('display_name_tile')));
      await tester.pumpAndSettle();
      await tester.enterText(
        find.byKey(const Key('display_name_field')),
        'Ayşe',
      );
      await tester.tap(find.byKey(const Key('display_name_save')));
      await tester.pumpAndSettle();
      expect(app.api.serverDisplayName, 'Ayşe');
      expect(find.text('Ayşe'), findsOneWidget);

      await tester.tap(find.byKey(const Key('display_name_tile')));
      await tester.pumpAndSettle();
      await tester.enterText(find.byKey(const Key('display_name_field')), '  ');
      await tester.tap(find.byKey(const Key('display_name_save')));
      await tester.pumpAndSettle();
      expect(app.api.serverDisplayName, isNull);
      expect(find.text('Eklemek için dokun (isteğe bağlı)'), findsOneWidget);
    });

    testWidgets('cancelling changes nothing', (tester) async {
      final app = await TestApp.signedIn();
      app.api.serverDisplayName = 'Ebru';
      await _openSettings(tester, app: app);

      await tester.tap(find.byKey(const Key('display_name_tile')));
      await tester.pumpAndSettle();
      await tester.enterText(
        find.byKey(const Key('display_name_field')),
        'Başka',
      );
      await tester.tap(find.byKey(const Key('display_name_cancel')));
      await tester.pumpAndSettle();

      expect(app.api.setDisplayNameCalls, 0);
      expect(find.text('Ebru'), findsOneWidget);
    });

    testWidgets('a server refusal is shown in Turkish and the name stays', (
      tester,
    ) async {
      final app = await TestApp.signedIn();
      app.api.serverDisplayName = 'Ebru';
      app.api.setDisplayNameError = apiError(
        'INVALID_DISPLAY_NAME',
        status: 422,
      );
      await _openSettings(tester, app: app);

      await tester.tap(find.byKey(const Key('display_name_tile')));
      await tester.pumpAndSettle();
      await tester.enterText(find.byKey(const Key('display_name_field')), 'X');
      await tester.tap(find.byKey(const Key('display_name_save')));
      await tester.pumpAndSettle();

      expect(find.text('Adın en fazla 40 karakter olabilir.'), findsOneWidget);
      expect(find.text('Ebru'), findsOneWidget);
    });
  });

  group('"Fiş görsellerini sakla"', () {
    testWidgets('is ON by default (receipt photos are warranty proof)', (
      tester,
    ) async {
      await _openSettings(tester);

      expect(find.text('Fiş görsellerini sakla'), findsOneWidget);
      expect(_receiptSwitch(tester).value, isTrue);
    });

    testWidgets('says that bank screenshots are never stored', (tester) async {
      await _openSettings(tester);

      expect(
        find.textContaining('Banka ekran görüntüleri hiçbir zaman saklanmaz'),
        findsOneWidget,
      );
    });

    testWidgets('turning it off is saved on the device', (tester) async {
      final app = await _openSettings(tester);

      await tester.tap(_keepImagesSwitchFinder);
      await tester.pumpAndSettle();

      expect(_receiptSwitch(tester).value, isFalse);
      expect(app.preferences.getBool('keep_receipt_images'), isFalse);
    });

    testWidgets('the choice survives a restart', (tester) async {
      final app = await _openSettings(tester);
      await tester.tap(_keepImagesSwitchFinder);
      await tester.pumpAndSettle();

      await tester.pumpWidget(const SizedBox()); // kill the app
      await _openSettings(tester, app: app); // start it again

      expect(_receiptSwitch(tester).value, isFalse);
    });

    testWidgets('can be turned back on', (tester) async {
      final app = await _openSettings(tester);
      await tester.tap(_keepImagesSwitchFinder);
      await tester.pumpAndSettle();

      await tester.tap(_keepImagesSwitchFinder);
      await tester.pumpAndSettle();

      expect(_receiptSwitch(tester).value, isTrue);
      expect(app.preferences.getBool('keep_receipt_images'), isTrue);
    });
  });

  testWidgets('shows the server status row', (tester) async {
    await _openSettings(tester);
    await scrollSettingsTo(tester, find.text('Sunucu: bağlı'));

    expect(find.text('Sunucu: bağlı'), findsOneWidget);
  });

  testWidgets('the back arrow returns to Home', (tester) async {
    await _openSettings(tester);

    await tester.tap(find.byType(BackButton));
    await tester.pumpAndSettle();

    expect(find.byKey(const Key('home_list')), findsOneWidget);
  });
}
