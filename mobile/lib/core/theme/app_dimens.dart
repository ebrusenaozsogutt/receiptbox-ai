import 'package:flutter/painting.dart';

import 'app_colors.dart';

/// Design tokens: spacing, corner radii, component sizes, shadows.

/// Spacing scale (logical pixels).
class AppSpacing {
  const AppSpacing._();

  static const double none = 0;
  static const double badgeV = 3; // vertical padding of a badge pill
  static const double xxxs = 2; // greeting to month on the home header
  static const double chipV = 5; // the change chip on the home spending card
  static const double chipH = 10;
  static const double xxs = 4;
  static const double xs = 6;
  static const double s = 8;
  static const double m = 12;
  static const double inputGap = 14; // between form fields, inside input boxes
  static const double rowV = 11; // vertical padding of a list row inside a card
  static const double l = 16;
  static const double xl = 20; // horizontal screen margin
  static const double xxl = 24;
  static const double xxxl = 32;
  static const double huge = 48;

  /// Horizontal margin of every screen.
  static const double screenH = xl;
}

/// Corner radii: 8 / 12 / 16 / 24 from the design, plus two component-specific ones.
class AppRadius {
  const AppRadius._();

  static const double xs = 4; // check boxes
  static const double s = 8;
  static const double m = 12; // buttons, inputs
  static const double l = 16; // cards
  static const double xl = 24; // bottom sheets
  static const double banner = 14; // review banner
  static const double thumbnail = 10; // receipt thumbnail, highlighted item row
  static const double pill = 999; // badges
  static const double segment =
      9; // selected segment inside a segmented control
  static const double navAddButton = 18; // the raised (+) button
  static const double iconButtonBox = 14; // the bell box on the home header
  static const double track = 3; // the thin category bars
  static const double chartBar = 6; // top corners of the payment chart bars

  static BorderRadius circular(double radius) => BorderRadius.circular(radius);
  static const BorderRadius card = BorderRadius.all(Radius.circular(l));
  static const BorderRadius control = BorderRadius.all(Radius.circular(m));
  static const BorderRadius sheetTop = BorderRadius.vertical(
    top: Radius.circular(xl),
  );
}

/// Sizes of components and icons.
class AppSizes {
  const AppSizes._();

  static const double minTapTarget =
      48; // accessibility minimum (WCAG, Material)
  static const double buttonHeight = 48;
  static const double inputHeight = 48;
  static const double borderWidth = 1;
  static const double borderWidthStrong =
      1.5; // secondary button, focused input

  static const double iconS = 18; // icons inside inputs
  static const double icon = 24;
  static const double iconAdd = 26; // the plus inside the (+) button
  static const double iconXl = 56; // icon on empty states / splash
  static const double iconButton = 44; // round icon buttons in app bars

  static const double navHeight = 76;
  static const double navAddButton = 56;
  static const double navTabMinWidth = 48;
  static const double navTabGap = 4; // icon to label
  static const double navHorizontalPadding = 20;

  /// Largest system text scale the bottom bar follows. Beyond it the labels would no longer
  /// fit in five slots on a narrow phone.
  static const double navMaxTextScale = 1.2;

  /// Largest system text scale the whole app follows (DECISIONS P-120): a safety net for screens
  /// and dialogs the layout stress test does not open. The main screens are tested at x2.0.
  static const double appMaxTextScale = 1.6;

  static const double progressThickness = 3;
  static const double progressSize = 28;
  static const double contentMaxWidth = 480; // keeps forms readable on tablets
  static const double dragHandleWidth = 40;
  static const double dragHandleHeight = 4;
  static const double emptyStateMaxWidth = 320;
  static const double switchTrackHeight = 28;

  /// The camera's round shutter button and its ring.
  static const double shutterButton = 72;
  static const double shutterRing = 4;

  /// The guide frame drawn over the camera preview (where the receipt should go).
  static const double guideFrameBorder = 2;

  /// Height of the text boxes on the capture result screen (masked / original text).
  static const double resultTextMaxHeight = 320;

  /// Receipt review screen (Figma "02 · Fiş Kontrol").
  static const double receiptThumbWidth = 56;
  static const double receiptThumbHeight = 72;
  static const double categoryDot = 10;
  static const double monthStripItem = 60; // one month in the home month strip
  static const double monthStripHeight =
      56; // the least height; grows with the font
  static const double monthStripItemMax =
      200; // the widest a month gets with a large font
  static const double fieldCheck =
      18; // green check / chevron at the end of a field
  static const double actionBarHeight = 80;
  static const double segmentedHeight = 40;
  static const double timeFieldWidth = 110;
  static const double documentThumb =
      88; // receipt image on the transaction detail

  /// Home screen (Figma "01 · Ana Sayfa").
  static const double monthChevron = 20;
  static const double bellIcon = 22;
  static const double categoryTrack = 6;
  static const double budgetTrack = 8;
  static const double paymentAvatar = 36;
  static const double chartBarWidth = 28;

  /// Assistant chat (P14, no Figma frame: built from the tokens above).
  static const double chatBubbleMaxWidth = 320;
  static const double typingDot = 6;
  static const double chartBarMaxHeight = 64;
}

class AppShadows {
  const AppShadows._();

  /// Shadow of the raised (+) button: 0 6 14, rgba(13, 94, 87, 0.30).
  static const List<BoxShadow> navAddButton = [
    BoxShadow(
      color: AppColors.primaryShadow,
      offset: Offset(0, 6),
      blurRadius: 14,
    ),
  ];

  /// Selected segment of a segmented control: 0 1 3, rgba(0, 0, 0, 0.08).
  static const List<BoxShadow> segment = [
    BoxShadow(
      color: AppColors.subtleShadow,
      offset: Offset(0, 1),
      blurRadius: 3,
    ),
  ];
}
