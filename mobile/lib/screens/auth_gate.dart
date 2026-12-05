import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../l10n/l10n.dart';
import '../providers/auth_provider.dart';
import '../theme/app_theme.dart';
import '../widgets/app_logo.dart';
import 'admin_shell.dart';
import 'login_screen.dart';
import 'main_shell.dart';
import 'register_screen.dart';

/// Ilovaning kirish darvozasi: hisobsiz foydalanuvchi do'konga kira olmaydi.
class RootGate extends StatelessWidget {
  const RootGate({super.key});

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    if (!auth.isLoggedIn) {
      return const AuthLandingScreen();
    }
    return auth.isAdmin ? const AdminShell() : const MainShell();
  }
}

class AuthLandingScreen extends StatelessWidget {
  const AuthLandingScreen({super.key});

  void _open(BuildContext context, Widget screen) {
    Navigator.of(context).push(
      MaterialPageRoute(builder: (_) => screen),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.white,
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.fromLTRB(24, 20, 24, 28),
          children: [
            const AppLogo(size: 40),
            const SizedBox(height: 38),
            Container(
              padding: const EdgeInsets.all(22),
              decoration: BoxDecoration(
                color: AppColors.black,
                borderRadius: BorderRadius.circular(24),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    context.tr('welcomeTitle'),
                    style: AppText.display(
                      size: 25,
                      color: Colors.white,
                      height: 1.15,
                    ),
                  ),
                  const SizedBox(height: 12),
                  Text(
                    context.tr('welcomeText'),
                    style: AppText.body(
                      size: 14,
                      color: Colors.white70,
                      height: 1.45,
                    ),
                  ),
                  const SizedBox(height: 22),
                  _feature(
                    context,
                    Icons.grid_view_rounded,
                    context.tr('featureCatalog'),
                  ),
                  _feature(
                    context,
                    Icons.local_shipping_outlined,
                    context.tr('featureDelivery'),
                  ),
                  _feature(
                    context,
                    Icons.verified_outlined,
                    context.tr('featureWarranty'),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 22),
            Text(
              context.tr('mandatoryNote'),
              style: AppText.body(
                size: 13,
                color: AppColors.muted,
                height: 1.4,
              ),
            ),
            const SizedBox(height: 22),
            FilledButton(
              onPressed: () => _open(
                context,
                const RegisterScreen(mandatory: true),
              ),
              child: Text(context.tr('registerButton')),
            ),
            const SizedBox(height: 10),
            OutlinedButton(
              onPressed: () => _open(
                context,
                const LoginScreen(mandatory: true),
              ),
              child: Text(context.tr('login')),
            ),
            const SizedBox(height: 26),
            Center(
              child: Text(
                'Quvvat · ${context.tr('version')} 1.2.0',
                style: AppText.body(size: 11, color: AppColors.muted),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _feature(BuildContext context, IconData icon, String text) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Row(
        children: [
          Container(
            width: 32,
            height: 32,
            decoration: BoxDecoration(
              color: AppColors.red.withValues(alpha: 0.16),
              borderRadius: BorderRadius.circular(9),
            ),
            child: Icon(icon, size: 17, color: AppColors.red),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Text(
              text,
              style: AppText.body(
                size: 13,
                color: Colors.white,
                weight: FontWeight.w500,
              ),
            ),
          ),
        ],
      ),
    );
  }
}
