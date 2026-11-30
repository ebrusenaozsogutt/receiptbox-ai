# ReceiptBox app icon (final, approved 2026-11-27)

Concept: an opaque line-art gold box (obsidian faces, gold edges) with a short receipt rising from its open lid; the receipt shows an upward stock-chart arrow. Luxury direction: obsidian background, thin gold frame, gold line work.

| File | Use |
|---|---|
| `receiptbox_icon_square.svg` / `.1024.png` / `.512.png` | Full-bleed square icon: Play Store (512 px) and legacy launcher icon source. The store/launcher applies its own mask. |
| `receiptbox_icon_rounded.svg` / `.1024.png` / `.512.png` | Rounded preview (as approved); for documents, slides, README, splash. |
| `receiptbox_adaptive_foreground.svg` | Android adaptive icon foreground: 108x108 canvas, transparent, art centred inside the 66-unit safe zone. No gold frame (masks would cut it). |
| `receiptbox_adaptive_background.svg` | Adaptive icon background: solid `#0B1412`. |
| `receiptbox_notification.svg` / `.96.png` | Status-bar / notification small icon: white silhouette on transparent (Android requires a monochrome icon). |

Colours: background `#0B1412`, box faces `#141E1C` / `#0E1715`, lid opening `#050807`, gold `#E2C383` / `#E9D19A` / `#C9A45C`.

For P16 (Claude Code): generate the launcher icons from these files (e.g. `flutter_launcher_icons` with adaptive foreground/background, or Android Studio Image Asset), set the notification small icon from `receiptbox_notification.svg`, and use the square 512 px PNG for the store listing. Do not redraw the artwork.
