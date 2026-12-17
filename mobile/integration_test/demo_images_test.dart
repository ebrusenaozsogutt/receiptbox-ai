// The demo pictures (docs/DEMO.md) through the REAL on-device OCR and masking. Needs no backend
// and no AI. Not part of CI (CI has no emulator). Run it when the pictures or the OCR change:
//
//   cd backend && uv run --with pillow python -m scripts.demo_images
//   python -m http.server 8765 --directory ai/datasets/demo        # keep running
//   cd mobile && flutter test integration_test/demo_images_test.dart -d emulator-5554
//
// `flutter test` re-installs the app: you have to log in again afterwards.

import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:path_provider/path_provider.dart';
import 'package:receiptbox/core/ocr/capture_temp_dir.dart';
import 'package:receiptbox/core/ocr/ocr_service.dart';
import 'package:receiptbox/core/ocr/pdf_page_renderer.dart';
import 'package:receiptbox/core/ocr/qr_service.dart';
import 'package:receiptbox/features/capture/data/capture_pipeline.dart';
import 'package:receiptbox/features/capture/domain/capture_payload.dart';

const _url = String.fromEnvironment(
  'SAMPLES_URL',
  defaultValue: 'http://10.0.2.2:8765',
);

Future<String> _read(String name, CaptureKind kind) async {
  final client = HttpClient();
  final folder = await Directory.systemTemp.createTemp('demo');
  final file = File('${folder.path}/$name');
  try {
    final response = await (await client.getUrl(Uri.parse('$_url/$name')))
        .close();
    expect(response.statusCode, 200, reason: 'Is the picture server running?');
    await response.pipe(file.openWrite());
  } finally {
    client.close(force: true);
  }
  final result =
      await CapturePipeline(
        ocr: OcrService(MlKitTextRecognitionEngine()),
        qr: QrService(MlKitQrScanEngine()),
        pdf: const PdfxPageRenderer(),
        tempDir: CaptureTempDir(getTemporaryDirectory),
      ).process(
        CaptureInput(
          file: file,
          isPdf: false,
          kind: kind,
          source: CaptureSource.gallery,
          captureDate: DateTime.now(),
        ),
      );
  // Made-up demo data, so it may be printed.
  // ignore: avoid_print
  print('--- $name\n${result.payload.maskedText}');
  return result.payload.maskedText;
}

/// The shop and its amount are on one line, as the server needs them.
Matcher _row(String shop, String amount) =>
    matches(RegExp('${RegExp.escape(shop)}.*${RegExp.escape(amount)}'));

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  testWidgets('the bank screen', (tester) async {
    final text = await tester.runAsync(
      () => _read('1_banka_ekrani.png', CaptureKind.bankScreenshot),
    );
    expect(text, _row('MIGROS TICARET', '417,35'));
    expect(text, _row('HEPSIBURADA', '1.249,90'));
    expect(text, contains('3/6'));
    expect(text, _row('STARBUCKS COFFEE', '195,00'));
    expect(text, _row('BITAKSI', '168,40'));
  });

  testWidgets('the Migros receipt', (tester) async {
    final text = await tester.runAsync(
      () => _read('2_migros_fisi.png', CaptureKind.receipt),
    );
    expect(text, contains('MIGROS TICARET'));
    expect(text, _row('YUMURTA 15LI', '112,50'));
    expect(text, _row('TOPLAM', '417,35'));
  });

  testWidgets('the MediaMarkt receipt', (tester) async {
    final text = await tester.runAsync(
      () => _read('3_mediamarkt_fisi.png', CaptureKind.receipt),
    );
    expect(text, contains('MEDIA MARKT'));
    expect(text, _row('TOPLAM', '4.299,00'));
  });
}
