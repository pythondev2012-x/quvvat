import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../l10n/l10n.dart';
import '../providers/auth_provider.dart';
import '../theme/app_theme.dart';
import '../utils/ui.dart';
import '../widgets/app_logo.dart';
import 'admin_products_screen.dart';

class AdminDashboardScreen extends StatelessWidget {
  const AdminDashboardScreen({super.key, required this.onNavigate});

  final ValueChanged<int> onNavigate;

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    final user = auth.user;
    final name = user?.fullName ?? user?.username ?? '';

    return Scaffold(
      backgroundColor: Colors.white,
      appBar: AppBar(
        automaticallyImplyLeading: false,
        title: Text(
          context.tr('adminDashboard'),
          style: AppText.display(size: 18),
        ),
        actions: [
          IconButton(
            tooltip: context.tr('logout'),
            onPressed: () => _logout(context),
            icon: const Icon(Icons.logout_rounded),
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 28),
        children: [
          Container(
            padding: const EdgeInsets.all(18),
            decoration: BoxDecoration(
              color: AppColors.black,
              borderRadius: BorderRadius.circular(20),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const AppLogo(size: 32, showText: false),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            context.tr('adminWelcome'),
                            style: AppText.body(
                              size: 12,
                              color: Colors.white70,
                            ),
                          ),
                          const SizedBox(height: 2),
                          Text(
                            name,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: AppText.display(
                              size: 18,
                              color: Colors.white,
                            ),
                          ),
                        ],
                      ),
                    ),
                    Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 10,
                        vertical: 6,
                      ),
                      decoration: BoxDecoration(
                        color: AppColors.red,
                        borderRadius: BorderRadius.circular(999),
                      ),
                      child: Text(
                        context.tr('adminBadge'),
                        style: AppText.body(
                          size: 10,
                          color: Colors.white,
                          weight: FontWeight.w600,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 14),
                Text(
                  context.tr('adminDashboardText'),
                  style: AppText.body(
                    size: 13,
                    color: Colors.white70,
                  ),
                ),
                if ((user?.phone ?? '').isNotEmpty) ...[
                  const SizedBox(height: 10),
                  Row(
                    children: [
                      const Icon(
                        Icons.phone_outlined,
                        size: 15,
                        color: Colors.white54,
                      ),
                      const SizedBox(width: 8),
                      Text(
                        user!.phone,
                        style: AppText.body(
                          size: 12,
                          color: Colors.white70,
                        ),
                      ),
                    ],
                  ),
                ],
              ],
            ),
          ),
          const SizedBox(height: 22),
          Text(
            context.tr('adminQuickActions'),
            style: AppText.display(size: 16),
          ),
          const SizedBox(height: 12),
          _action(
            context,
            icon: Icons.inventory_2_rounded,
            title: context.tr('productsWindow'),
            subtitle: 'Mahsulotlarni boshqarish',
            onTap: () {
              Navigator.of(context).push(
                MaterialPageRoute(builder: (_) => const AdminProductsScreen()),
              );
            },
          ),
          _action(
            context,
            icon: Icons.point_of_sale_rounded,
            title: context.tr('posTitle'),
            subtitle: context.tr('adminPosDesc'),
            onTap: () => onNavigate(1),
          ),
          _action(
            context,
            icon: Icons.analytics_rounded,
            title: context.tr('analyticsTitle'),
            subtitle: context.tr('adminAnalyticsDesc'),
            onTap: () => onNavigate(2),
          ),
          _action(
            context,
            icon: Icons.receipt_long_rounded,
            title: context.tr('ordersSection'),
            subtitle: context.tr('adminOrdersDesc'),
            onTap: () => onNavigate(3),
          ),
          _action(
            context,
            icon: Icons.manage_accounts_outlined,
            title: context.tr('profile'),
            subtitle: context.tr('adminProfileDesc'),
            onTap: () => onNavigate(4),
          ),
        ],
      ),
    );
  }

  Widget _action(
    BuildContext context, {
    required IconData icon,
    required String title,
    required String subtitle,
    required VoidCallback onTap,
  }) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Material(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(14),
          child: Ink(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(14),
              border: Border.all(color: AppColors.line),
            ),
            child: Row(
              children: [
                Container(
                  width: 42,
                  height: 42,
                  decoration: BoxDecoration(
                    color: AppColors.red.withValues(alpha: 0.1),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Icon(icon, size: 21, color: AppColors.red),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        title,
                        style: AppText.body(
                          size: 14,
                          weight: FontWeight.w600,
                        ),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        subtitle,
                        style: AppText.body(
                          size: 12,
                          color: AppColors.muted,
                        ),
                      ),
                    ],
                  ),
                ),
                const Icon(
                  Icons.chevron_right_rounded,
                  color: AppColors.muted,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Future<void> _logout(BuildContext context) async {
    final confirmed = await confirmDialog(
      context,
      title: context.tr('logout'),
      message: context.tr('logoutConfirm'),
      confirmLabel: context.tr('logout'),
      destructive: true,
    );
    if (!confirmed || !context.mounted) {
      return;
    }
    await context.read<AuthProvider>().logout();
  }
}
