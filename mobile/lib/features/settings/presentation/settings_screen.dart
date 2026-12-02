import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../reminders/presentation/notification_settings_section.dart';
import '../../../core/networking/api_error.dart';
import '../../../core/storage/settings_store.dart';
import '../../../core/theme/app_button_styles.dart';
import '../../../core/theme/app_colors.dart';
import '../../../core/theme/app_dimens.dart';
import '../../../core/theme/app_text_styles.dart';
import '../../auth/presentation/auth_controller.dart';
import '../../health/presentation/server_status_tile.dart';

/// Settings (opened from the Home app bar): privacy toggle, server status, sign out and
/// delete account. Leaving the signed-in state is handled by the router.
class SettingsScreen extends ConsumerStatefulWidget {
  const SettingsScreen({super.key});

  @override
  ConsumerState<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends ConsumerState<SettingsScreen> {
  bool _busy = false;

  Future<void> _logout() async {
    setState(() => _busy = true);
    await ref.read(authProvider.notifier).logout();
    // The router now shows Login; this screen is gone.
  }

  Future<void> _setAiConsent(bool value) async {
    try {
      await ref.read(authProvider.notifier).setAiConsent(value);
    } on ApiError {
      if (!mounted) return;
      // The choice is saved on this device and will be sent again; say so.
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text(
            'Ayar bu cihaza kaydedildi ama sunucuya iletilemedi. '
            'Bağlantı gelince yeniden denenecek.',
          ),
        ),
      );
    }
  }

  Future<void> _confirmAndDelete() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Hesabını sil?'),
        content: const Text(
          'Tüm fişlerin, harcamaların ve ürünlerin kalıcı olarak silinir. '
          'Bu işlem geri alınamaz.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(false),
            child: const Text('İptal'),
          ),
          FilledButton(
            style: AppButtonStyles.danger(),
            onPressed: () => Navigator.of(dialogContext).pop(true),
            child: const Text('Hesabı sil'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;

    setState(() => _busy = true);
    try {
      // On success the router shows Register (this device no longer has an account).
      await ref.read(authProvider.notifier).deleteAccount();
    } on ApiError catch (error) {
      if (!mounted) return;
      setState(() => _busy = false);
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(error.message)));
    }
  }

  /// "Adın": a small dialog; blank removes the name. It is personal data and stays out of
  /// everything sent to the AI service.
  Future<void> _editName() async {
    final saved = await showDialog<String>(
      context: context,
      builder: (_) =>
          _NameDialog(initial: ref.read(authProvider).user?.displayName ?? ''),
    );
    if (saved == null || !mounted) return;
    final messenger = ScaffoldMessenger.of(context);
    try {
      await ref.read(authProvider.notifier).setDisplayName(saved);
    } on ApiError catch (error) {
      messenger.showSnackBar(SnackBar(content: Text(error.message)));
    }
  }

  @override
  Widget build(BuildContext context) {
    final email = ref.watch(authProvider).user?.email;
    final name = ref.watch(authProvider).user?.displayName;
    final keepImages = ref.watch(keepReceiptImagesProvider);
    final aiConsent = ref.watch(aiConsentProvider);

    return Scaffold(
      appBar: AppBar(title: const Text('Ayarlar')),
      body: ListView(
        padding: const EdgeInsets.all(AppSpacing.screenH),
        children: [
          const _SectionLabel('HESAP'),
          Card(
            child: Column(
              children: [
                ListTile(
                  key: const Key('display_name_tile'),
                  leading: const Icon(Icons.badge_outlined),
                  title: const Text('Adın'),
                  subtitle: Text(
                    name == null || name.isEmpty
                        ? 'Eklemek için dokun (isteğe bağlı)'
                        : name,
                  ),
                  trailing: const Icon(Icons.edit_outlined),
                  onTap: _busy ? null : _editName,
                ),
                const Divider(),
                ListTile(
                  leading: const Icon(Icons.person_outline),
                  title: const Text('E-posta'),
                  subtitle: Text(email ?? '—'),
                ),
              ],
            ),
          ),
          const SizedBox(height: AppSpacing.xxl),
          const _SectionLabel('GİZLİLİK'),
          Card(
            child: SwitchListTile(
              key: const Key('ai_consent_switch'),
              contentPadding: const EdgeInsets.symmetric(
                horizontal: AppSpacing.l,
              ),
              title: const Text('Yapay zekâ ile fiş okuma'),
              subtitle: const Text(
                'Açıkken, fişten okunan ve kişisel bilgileri silinmiş metin '
                'harici bir yapay zekâ servisine gönderilir. Asistan da bu izinle '
                'çalışır: sorun ve cevap için gereken kayıtların aynı servise gider. '
                'Kapalıyken yalnızca elle giriş yapabilirsin.',
              ),
              value: aiConsent,
              onChanged: _setAiConsent,
            ),
          ),
          const SizedBox(height: AppSpacing.s),
          Card(
            child: SwitchListTile(
              key: const Key('keep_images_switch'),
              contentPadding: const EdgeInsets.symmetric(
                horizontal: AppSpacing.l,
              ),
              title: const Text('Fiş görsellerini sakla'),
              subtitle: const Text(
                'Fiş fotoğrafları garanti kanıtı olarak saklanır. '
                'Banka ekran görüntüleri hiçbir zaman saklanmaz.',
              ),
              value: keepImages,
              onChanged: (value) =>
                  ref.read(keepReceiptImagesProvider.notifier).set(value),
            ),
          ),
          const SizedBox(height: AppSpacing.xxl),
          const _SectionLabel('BİLDİRİMLER'),
          const NotificationSettingsSection(),
          const SizedBox(height: AppSpacing.xxl),
          const _SectionLabel('BAĞLANTI'),
          const Card(child: ServerStatusTile()),
          const SizedBox(height: AppSpacing.xxxl),
          OutlinedButton(
            onPressed: _busy ? null : _logout,
            child: const Text('Çıkış yap'),
          ),
          const SizedBox(height: AppSpacing.s),
          TextButton(
            style: AppButtonStyles.dangerText(),
            onPressed: _busy ? null : _confirmAndDelete,
            child: const Text('Hesabı sil'),
          ),
        ],
      ),
    );
  }
}

class _SectionLabel extends StatelessWidget {
  const _SectionLabel(this.text);

  final String text;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: AppSpacing.s),
      child: Text(
        text, // already upper case: Dart's toUpperCase() would turn 'i' into 'I', not 'İ'
        style: AppTextStyles.overline.copyWith(color: AppColors.textMuted),
      ),
    );
  }
}

/// The "Adın" dialog. It owns its text controller, so the controller outlives the closing
/// animation of the dialog.
class _NameDialog extends StatefulWidget {
  const _NameDialog({required this.initial});

  final String initial;

  @override
  State<_NameDialog> createState() => _NameDialogState();
}

class _NameDialogState extends State<_NameDialog> {
  late final _controller = TextEditingController(text: widget.initial);

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: const Text('Adın'),
      content: TextField(
        key: const Key('display_name_field'),
        controller: _controller,
        autofocus: true,
        maxLength: 40,
        textCapitalization: TextCapitalization.words,
        decoration: const InputDecoration(
          hintText: 'Boş bırakırsan ana ekranda yalnızca "Merhaba" yazar',
        ),
      ),
      actions: [
        TextButton(
          key: const Key('display_name_cancel'),
          onPressed: () => Navigator.of(context).pop(),
          child: const Text('İptal'),
        ),
        FilledButton(
          key: const Key('display_name_save'),
          onPressed: () => Navigator.of(context).pop(_controller.text),
          child: const Text('Kaydet'),
        ),
      ],
    );
  }
}
