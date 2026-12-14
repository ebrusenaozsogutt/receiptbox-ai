import 'package:material_ui/material_ui.dart';

import '../theme/app_dimens.dart';
import '../theme/app_text_styles.dart';

/// The title row at the top of a main tab, with optional action buttons on the right.
class ScreenHeader extends StatelessWidget {
  const ScreenHeader({super.key, required this.title, this.actions = const []});

  final String title;
  final List<Widget> actions;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(
        AppSpacing.screenH,
        AppSpacing.l,
        AppSpacing.screenH,
        AppSpacing.s,
      ),
      // The least height, not a fixed one: a large system font must not clip the title.
      child: ConstrainedBox(
        constraints: const BoxConstraints(minHeight: AppSizes.iconButton),
        child: Row(
          children: [
            // One word titles: shrink rather than break inside the word.
            Expanded(
              child: FittedBox(
                fit: BoxFit.scaleDown,
                alignment: AlignmentDirectional.centerStart,
                child: Text(title, maxLines: 1, style: AppTextStyles.titleL),
              ),
            ),
            ...actions,
          ],
        ),
      ),
    );
  }
}
