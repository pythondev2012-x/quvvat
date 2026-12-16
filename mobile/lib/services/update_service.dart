import 'dart:io' show Platform;

import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import '../config/app_version.dart';
import '../l10n/l10n.dart';
import '../utils/parsers.dart';
import 'api_client.dart';

class UpdateService {
  static bool _checked = false;

  /// Serverdan oxirgi versiyani tekshiradi va yangilanish bo'lsa dialog ko'rsatadi.
  static Future<void> check(BuildContext context, ApiClient api) async {
    if (_checked) return;
    _checked = true;
    try {
      final data = await api.get('/app-version/');
      final platformKey = Platform.isIOS ? 'ios' : 'android';
      final info = asMap(asMap(data)[platformKey]);
      final latestCode = asInt(info['version_code']);
      final latestName = asString(info['version_name']);
      final url = asString(info['url']);
      if (latestCode <= AppVersion.code || url.isEmpty) return;
      if (!context.mounted) return;
      await showDialog<void>(
        context: context,
        builder: (ctx) => AlertDialog(
          title: Text(ctx.tr('updateAvailable')),
          content: Text(
            '${ctx.tr('updateAvailableText')}\n\n'
            '${ctx.tr('currentVersion')}: ${AppVersion.name}\n'
            '${ctx.tr('newVersion')}: ${latestName.isEmpty ? latestCode : latestName}',
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(ctx).pop(),
              child: Text(ctx.tr('later')),
            ),
            FilledButton(
              onPressed: () async {
                final uri = Uri.parse(url);
                await launchUrl(uri, mode: LaunchMode.externalApplication);
                if (ctx.mounted) Navigator.of(ctx).pop();
              },
              child: Text(ctx.tr('updateNow')),
            ),
          ],
        ),
      );
    } catch (_) {
      // Yangilanish tekshiruvi xatosi ilovani to'xtatmasin.
    }
  }
}
