import 'dart:io';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:image/image.dart' as img;
import 'package:receiptbox/core/ocr/image_preprocessor.dart';

Uint8List jpeg(int width, int height, {int? exifOrientation}) {
  final image = img.Image(width: width, height: height);
  img.fill(image, color: img.ColorRgb8(240, 240, 240));
  if (exifOrientation != null) {
    image.exif.imageIfd.orientation = exifOrientation;
  }
  return Uint8List.fromList(img.encodeJpg(image));
}

void main() {
  // Real-data finding 2026-12-03: iPhone photos are HEIC, which the Dart decoder cannot read.
  group('a format only the phone can decode (HEIC)', () {
    late Directory dir;
    setUp(() async => dir = await Directory.systemTemp.createTemp('prep_test'));
    tearDown(() async => dir.delete(recursive: true));

    Future<File> heicLike() async => File('${dir.path}/IMG_0001.HEIC')
      ..writeAsBytesSync([
        0,
        0,
        0,
        40,
        0x66,
        0x74,
        0x79,
        0x70,
        0x68,
        0x65,
        0x69,
        0x63,
      ]);

    test('goes to the phone decoder and comes out as a resized JPEG', () async {
      var asked = 0;
      final preprocessor = ImagePreprocessor(
        fallbackDecoder: (bytes) async {
          asked++;
          return (rgba: Uint8List(3000 * 1500 * 4), width: 3000, height: 1500);
        },
      );

      final result = await preprocessor.prepareWithSize(await heicLike(), dir);

      expect(asked, 1);
      expect(result.longEdge, 2000);
      final out = img.decodeJpg(result.file.readAsBytesSync())!;
      expect((out.width, out.height), (2000, 1000));
    });

    test('is still refused when the phone cannot read it either', () async {
      final preprocessor = ImagePreprocessor(
        fallbackDecoder: (_) async => null,
      );

      await expectLater(
        preprocessor.prepareWithSize(await heicLike(), dir),
        throwsA(isA<UnsupportedImageException>()),
      );
    });

    test('a JPEG never asks the phone decoder', () async {
      var asked = 0;
      final preprocessor = ImagePreprocessor(
        fallbackDecoder: (_) async {
          asked++;
          return null;
        },
      );
      final file = File('${dir.path}/a.jpg')..writeAsBytesSync(jpeg(800, 600));

      final result = await preprocessor.prepareWithSize(file, dir);

      expect(asked, 0);
      expect(result.longEdge, 800);
    });
  });

  // Real-data finding 2026-12-02: 576x1024 photos made the text reader confuse digits.
  test('the long edge of the result is reported and small photos count as low resolution', () {
    expect(ImagePreprocessor.processWithSize(jpeg(576, 1024)).longEdge, 1024);
    expect(ImagePreprocessor.processWithSize(jpeg(4000, 3000)).longEdge, 2000);
    expect(
      ImagePreprocessor.processWithSize(jpeg(576, 1024)).longEdge <
          ImagePreprocessor.lowResolutionLongEdge,
      isTrue,
    );
    expect(
      ImagePreprocessor.processWithSize(jpeg(1600, 1200)).longEdge <
          ImagePreprocessor.lowResolutionLongEdge,
      isFalse,
    );
  });

  test('a big photo is scaled so that the long edge is 2000 px and the ratio stays', () {
    final out = img.decodeJpg(
      ImagePreprocessor.processBytes(jpeg(4000, 3000)),
    )!;
    expect(out.width, 2000);
    expect(out.height, 1500);
  });

  test('a tall receipt photo is limited on its height', () {
    final out = img.decodeJpg(
      ImagePreprocessor.processBytes(jpeg(1000, 5000)),
    )!;
    expect(out.height, 2000);
    expect(out.width, 400);
  });

  test('a small image is not scaled up', () {
    final out = img.decodeJpg(ImagePreprocessor.processBytes(jpeg(800, 600)))!;
    expect(out.width, 800);
    expect(out.height, 600);
  });

  test('the EXIF rotation is applied to the pixels and the tag is gone', () {
    // Orientation 6 = the phone was held sideways; the viewer must rotate 90 degrees.
    final out = img.decodeJpg(
      ImagePreprocessor.processBytes(jpeg(600, 300, exifOrientation: 6)),
    )!;
    expect(out.width, 300);
    expect(out.height, 600);
    expect(out.exif.imageIfd.orientation, anyOf(isNull, 1));
  });

  test('the output carries no EXIF data at all', () {
    final withExif = jpeg(100, 100, exifOrientation: 1);
    final out = img.decodeJpg(ImagePreprocessor.processBytes(withExif))!;
    expect(out.exif.isEmpty, isTrue);
  });

  test('bytes that are not an image are rejected', () {
    expect(
      () => ImagePreprocessor.processBytes(Uint8List.fromList([1, 2, 3, 4])),
      throwsA(isA<UnsupportedImageException>()),
    );
  });
}
