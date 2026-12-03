import 'dart:io';
import 'dart:typed_data';
import 'dart:ui' as ui;

import 'package:flutter/foundation.dart' show compute;
import 'package:image/image.dart' as img;

class UnsupportedImageException implements Exception {
  const UnsupportedImageException();

  @override
  String toString() => 'UnsupportedImageException';
}

/// Raw pixels decoded by the phone itself (RGBA, 8 bits per channel).
typedef RgbaImage = ({Uint8List rgba, int width, int height});

/// Decodes what the Dart decoder cannot read; null when the phone cannot read it either.
typedef FallbackDecoder = Future<RgbaImage?> Function(Uint8List bytes);

/// Makes an image ready for OCR: rotates it upright by its EXIF orientation and scales the
/// long edge down to at most [maxLongEdge] pixels. No other image processing.
///
/// The result is a NEW JPEG without any metadata: the EXIF block (camera, GPS location...) is
/// not copied. The caller owns the new file and must delete it.
///
/// JPEG, PNG, WebP ... are decoded in Dart. iPhone photos are HEIC, which the Dart decoder cannot
/// read (real-data finding 2026-12-03: every full-size receipt photo was refused as "not a
/// photo"); those are decoded by the phone's own decoder ([fallbackDecoder], Android 9+), which
/// also applies the photo's rotation.
class ImagePreprocessor {
  const ImagePreprocessor({this.fallbackDecoder = decodeWithPlatform});

  final FallbackDecoder fallbackDecoder;

  static const maxLongEdge = 2000;
  static const _jpegQuality = 90;

  /// Below this long edge (pixels) the print on a receipt is only a few pixels high and the text
  /// reader starts to confuse digits (real-data finding 2026-12-02: 576x1024 photos).
  static const lowResolutionLongEdge = 1200;

  Future<File> prepare(File source, Directory outputDirectory) async =>
      (await prepareWithSize(source, outputDirectory)).file;

  /// Like [prepare], also telling the long edge of the result in pixels.
  Future<({File file, int longEdge})> prepareWithSize(
    File source,
    Directory outputDirectory,
  ) async {
    final bytes = await source.readAsBytes();
    ({Uint8List bytes, int longEdge}) processed;
    try {
      // Decoding a 12-megapixel photo takes a moment: do it away from the UI thread.
      processed = await compute(processWithSize, bytes);
    } on UnsupportedImageException {
      final decoded = await fallbackDecoder(bytes);
      if (decoded == null) rethrow;
      processed = await compute(processRgba, decoded);
    }
    final output = File(
      '${outputDirectory.path}${Platform.pathSeparator}page_${DateTime.now().microsecondsSinceEpoch}.jpg',
    );
    await output.writeAsBytes(processed.bytes, flush: true);
    return (file: output, longEdge: processed.longEdge);
  }

  /// The pure part (also used by the tests): bytes in, JPEG bytes out.
  /// Throws [UnsupportedImageException] when the bytes are not an image Dart can read.
  static Uint8List processBytes(Uint8List bytes) =>
      processWithSize(bytes).bytes;

  /// [processBytes] plus the long edge of the result in pixels.
  static ({Uint8List bytes, int longEdge}) processWithSize(Uint8List bytes) {
    final decoded = img.decodeImage(bytes);
    if (decoded == null) throw const UnsupportedImageException();
    // applies the EXIF rotation, then clears the tag
    return _finish(img.bakeOrientation(decoded));
  }

  /// Pixels the phone decoded (already upright) -> JPEG bytes and the long edge.
  static ({Uint8List bytes, int longEdge}) processRgba(RgbaImage raw) =>
      _finish(
        img.Image.fromBytes(
          width: raw.width,
          height: raw.height,
          bytes: raw.rgba.buffer,
          bytesOffset: raw.rgba.offsetInBytes,
          numChannels: 4,
          order: img.ChannelOrder.rgba,
        ),
      );

  static ({Uint8List bytes, int longEdge}) _finish(img.Image upright) {
    var image = upright;
    final longEdge = image.width > image.height ? image.width : image.height;
    if (longEdge > maxLongEdge) {
      image = image.width >= image.height
          ? img.copyResize(
              image,
              width: maxLongEdge,
              interpolation: img.Interpolation.average,
            )
          : img.copyResize(
              image,
              height: maxLongEdge,
              interpolation: img.Interpolation.average,
            );
    }
    return (
      bytes: Uint8List.fromList(img.encodeJpg(image, quality: _jpegQuality)),
      longEdge: image.width > image.height ? image.width : image.height,
    );
  }

  /// The phone's own image decoder (Flutter engine; on Android 9+ it reads HEIC / HEIF).
  static Future<RgbaImage?> decodeWithPlatform(Uint8List bytes) async {
    try {
      final codec = await ui.instantiateImageCodec(bytes);
      final frame = await codec.getNextFrame();
      final image = frame.image;
      final data = await image.toByteData(format: ui.ImageByteFormat.rawRgba);
      final result = data == null
          ? null
          : (
              rgba: data.buffer.asUint8List(
                data.offsetInBytes,
                data.lengthInBytes,
              ),
              width: image.width,
              height: image.height,
            );
      image.dispose();
      codec.dispose();
      return result;
    } on Object {
      return null; // not an image the phone can read either
    }
  }
}
