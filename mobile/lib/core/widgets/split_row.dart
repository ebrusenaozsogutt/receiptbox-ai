import 'dart:math' as math;

import 'package:flutter/rendering.dart';
import 'package:material_ui/material_ui.dart';

import '../theme/app_dimens.dart';

/// A label on the left and a part that must not shrink on the right (an amount, a chip, a
/// button). With room, they sit side by side and the label gets the rest of the width; when the
/// right part would leave the label less than [minStartFraction] of the row, or less than its
/// longest word (a narrow phone, a large system font), the right part moves under the label
/// instead of overflowing.
///
/// Owner report 2026-12-13 (DECISIONS P-120): `Row(Expanded(label), Text(amount))` overflowed
/// on a real phone with a large font, because the amount alone can be wider than the row.
class SplitRow
    extends SlottedMultiChildRenderObjectWidget<SplitRowSlot, RenderBox> {
  const SplitRow({
    super.key,
    required this.start,
    required this.end,
    this.gap = AppSpacing.s,
    this.runGap = AppSpacing.xxxs,
    this.minStartFraction = 0.4,
    this.endAlignment = SplitEndAlignment.end,
  });

  final Widget start;
  final Widget end;

  /// Space between the two parts side by side, and between the lines when stacked.
  final double gap;
  final double runGap;

  /// The share of the width the label keeps before the right part moves down.
  final double minStartFraction;

  /// Where the right part goes when it moved under the label.
  final SplitEndAlignment endAlignment;

  @override
  Iterable<SplitRowSlot> get slots => SplitRowSlot.values;

  @override
  Widget? childForSlot(SplitRowSlot slot) => switch (slot) {
    SplitRowSlot.start => start,
    SplitRowSlot.end => end,
  };

  @override
  RenderSplitRow createRenderObject(BuildContext context) =>
      RenderSplitRow(gap, runGap, minStartFraction, endAlignment);

  @override
  void updateRenderObject(BuildContext context, RenderSplitRow renderObject) {
    renderObject
      ..gap = gap
      ..runGap = runGap
      ..minStartFraction = minStartFraction
      ..endAlignment = endAlignment;
  }
}

enum SplitEndAlignment { start, end }

/// The two places of a [SplitRow].
enum SplitRowSlot { start, end }

class RenderSplitRow extends RenderBox
    with SlottedContainerRenderObjectMixin<SplitRowSlot, RenderBox> {
  RenderSplitRow(
    this._gap,
    this._runGap,
    this._minStartFraction,
    this._endAlignment,
  );

  double _gap;
  set gap(double value) {
    if (value == _gap) return;
    _gap = value;
    markNeedsLayout();
  }

  double _runGap;
  set runGap(double value) {
    if (value == _runGap) return;
    _runGap = value;
    markNeedsLayout();
  }

  double _minStartFraction;
  set minStartFraction(double value) {
    if (value == _minStartFraction) return;
    _minStartFraction = value;
    markNeedsLayout();
  }

  SplitEndAlignment _endAlignment;
  set endAlignment(SplitEndAlignment value) {
    if (value == _endAlignment) return;
    _endAlignment = value;
    markNeedsLayout();
  }

  RenderBox? get _start => childForSlot(SplitRowSlot.start);
  RenderBox? get _end => childForSlot(SplitRowSlot.end);

  @override
  Iterable<RenderBox> get children => [?_start, ?_end];

  /// Whether the two parts fit side by side in [maxWidth]: the label keeps at least
  /// [_minStartFraction] of the row and is never broken inside a word ("Haftala-ra göre",
  /// owner report 2026-12-13).
  bool _sideBySide(double maxWidth) {
    final end = _end;
    if (end == null || !maxWidth.isFinite) return true;
    final left = maxWidth - end.getMaxIntrinsicWidth(double.infinity) - _gap;
    final startMin = _start?.getMinIntrinsicWidth(double.infinity) ?? 0;
    return left >= maxWidth * _minStartFraction && left >= startMin;
  }

  Size _layout(BoxConstraints constraints, {required bool dry}) {
    final start = _start;
    final end = _end;
    final maxWidth = constraints.maxWidth;
    Size measure(RenderBox child, BoxConstraints c) => dry
        ? child.getDryLayout(c)
        : (child..layout(c, parentUsesSize: true)).size;

    if (_sideBySide(maxWidth)) {
      final endSize = end == null
          ? Size.zero
          : measure(end, BoxConstraints(maxWidth: maxWidth));
      final startWidth = math.max(
        0.0,
        maxWidth - endSize.width - (end == null ? 0 : _gap),
      );
      final startSize = start == null
          ? Size.zero
          : measure(
              start,
              BoxConstraints(minWidth: startWidth, maxWidth: startWidth),
            );
      // A taller box (the minimum height of an input field) keeps the parts in its middle.
      final size = constraints.constrain(
        Size(maxWidth, math.max(startSize.height, endSize.height)),
      );
      if (!dry) {
        if (start != null) {
          _offset(start, Offset(0, (size.height - startSize.height) / 2));
        }
        if (end != null) {
          _offset(
            end,
            Offset(
              maxWidth - endSize.width,
              (size.height - endSize.height) / 2,
            ),
          );
        }
      }
      return size;
    }

    final startSize = start == null
        ? Size.zero
        : measure(
            start,
            BoxConstraints(minWidth: maxWidth, maxWidth: maxWidth),
          );
    final endSize = measure(end!, BoxConstraints(maxWidth: maxWidth));
    final below = startSize.height + (start == null ? 0 : _runGap);
    final size = constraints.constrain(Size(maxWidth, below + endSize.height));
    final top = (size.height - below - endSize.height) / 2;
    if (!dry) {
      if (start != null) _offset(start, Offset(0, top));
      _offset(
        end,
        Offset(
          _endAlignment == SplitEndAlignment.start
              ? 0.0
              : maxWidth - endSize.width,
          top + below,
        ),
      );
    }
    return size;
  }

  void _offset(RenderBox child, Offset offset) =>
      (child.parentData! as BoxParentData).offset = offset;

  @override
  void performLayout() => size = _layout(constraints, dry: false);

  @override
  Size computeDryLayout(BoxConstraints constraints) =>
      _layout(constraints, dry: true);

  @override
  double computeMinIntrinsicWidth(double height) => math.max(
    _start?.getMinIntrinsicWidth(height) ?? 0,
    _end?.getMinIntrinsicWidth(height) ?? 0,
  );

  @override
  double computeMaxIntrinsicWidth(double height) =>
      (_start?.getMaxIntrinsicWidth(height) ?? 0) +
      _gap +
      (_end?.getMaxIntrinsicWidth(height) ?? 0);

  @override
  double computeMinIntrinsicHeight(double width) =>
      _layout(BoxConstraints(maxWidth: width), dry: true).height;

  @override
  double computeMaxIntrinsicHeight(double width) =>
      computeMinIntrinsicHeight(width);

  @override
  void paint(PaintingContext context, Offset offset) {
    for (final child in children) {
      context.paintChild(
        child,
        offset + (child.parentData! as BoxParentData).offset,
      );
    }
  }

  @override
  bool hitTestChildren(BoxHitTestResult result, {required Offset position}) {
    for (final child in children.toList().reversed) {
      final offset = (child.parentData! as BoxParentData).offset;
      final hit = result.addWithPaintOffset(
        offset: offset,
        position: position,
        hitTest: (result, transformed) =>
            child.hitTest(result, position: transformed),
      );
      if (hit) return true;
    }
    return false;
  }
}
