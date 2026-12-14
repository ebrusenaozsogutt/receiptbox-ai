import 'package:material_ui/material_ui.dart';

import '../theme/app_colors.dart';
import '../theme/app_dimens.dart';
import '../theme/app_text_styles.dart';

/// One bar of a [LabeledBars] chart.
class LabeledBar {
  const LabeledBar({
    required this.label,
    required this.value,
    required this.tooltip,
  });

  final String label;
  final int value;
  final String tooltip;
}

/// A small bar chart with a label under every bar ("Önümüzdeki aylar" on Home, the trend on
/// Analiz). The bars have a fixed height; the labels take the height their text needs and shrink
/// to the width of their bar, so a large system font cannot overflow the chart (owner report
/// 2026-12-13: a fixed label strip of 16 px overflowed by 8 px).
class LabeledBars extends StatelessWidget {
  const LabeledBars({
    super.key,
    required this.bars,
    required this.isHighlighted,
    required this.keyPrefix,
    this.onTap,
    this.highlightLabels = false,
    this.barWidth,
  });

  final List<LabeledBar> bars;

  /// The dark bar(s); the others are light.
  final bool Function(int index) isHighlighted;

  /// Keys of the bars: `<prefix><index>`.
  final String keyPrefix;
  final ValueChanged<int>? onTap;

  /// Whether the label of a dark bar is dark too.
  final bool highlightLabels;

  /// A fixed bar width; null = 60 % of the bar's share of the width.
  final double? barWidth;

  @override
  Widget build(BuildContext context) {
    final largest = bars.fold<int>(0, (m, b) => b.value > m ? b.value : m);
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        for (var i = 0; i < bars.length; i++) Expanded(child: _bar(i, largest)),
      ],
    );
  }

  Widget _bar(int i, int largest) {
    final bar = bars[i];
    final highlighted = isHighlighted(i);
    final height = largest <= 0
        ? 0.0
        : AppSizes.chartBarMaxHeight * bar.value / largest;
    final shape = BoxDecoration(
      color: highlighted ? AppColors.primary : AppColors.primarySoft,
      borderRadius: BorderRadius.vertical(
        top: Radius.circular(AppRadius.chartBar),
      ),
    );
    final column = Column(
      key: Key('$keyPrefix$i'),
      children: [
        SizedBox(
          height: AppSizes.chartBarMaxHeight,
          child: Align(
            alignment: Alignment.bottomCenter,
            child: Tooltip(
              message: bar.tooltip,
              child: barWidth == null
                  ? FractionallySizedBox(
                      widthFactor: 0.6,
                      child: Container(height: height, decoration: shape),
                    )
                  : Container(
                      width: barWidth,
                      height: height,
                      decoration: shape,
                    ),
            ),
          ),
        ),
        const SizedBox(height: AppSpacing.xs),
        // A little air on both sides so neighbouring labels ("16–22", "23–29") never touch.
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: AppSpacing.xxxs),
          child: FittedBox(
            fit: BoxFit.scaleDown,
            child: Text(
              bar.label,
              maxLines: 1,
              style: AppTextStyles.caption.copyWith(
                color: highlighted && highlightLabels
                    ? AppColors.primary
                    : AppColors.textSubtle,
              ),
            ),
          ),
        ),
      ],
    );
    final tap = onTap;
    if (tap == null) return column;
    return InkWell(
      borderRadius: AppRadius.control,
      onTap: () => tap(i),
      child: column,
    );
  }
}
