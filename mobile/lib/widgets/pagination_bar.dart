import 'package:flutter/material.dart';

import '../theme/app_theme.dart';

/// Raqamli sahifalash (websitedagi kabi): ‹ 1 … 4 5 6 … 20 ›
class PaginationBar extends StatelessWidget {
  const PaginationBar({
    super.key,
    required this.currentPage,
    required this.totalPages,
    required this.onPageSelected,
  });

  final int currentPage;
  final int totalPages;
  final ValueChanged<int> onPageSelected;

  List<int?> _window({int radius = 2}) {
    if (totalPages <= 7) {
      return List<int?>.generate(totalPages, (i) => i + 1);
    }
    final pages = <int>{1, totalPages};
    final start = (currentPage - radius).clamp(1, totalPages);
    final end = (currentPage + radius).clamp(1, totalPages);
    for (var i = start; i <= end; i++) {
      pages.add(i);
    }
    final ordered = pages.toList()..sort();
    final result = <int?>[];
    var prev = 0;
    for (final n in ordered) {
      if (prev != 0 && n - prev > 1) result.add(null);
      result.add(n);
      prev = n;
    }
    return result;
  }

  @override
  Widget build(BuildContext context) {
    if (totalPages <= 1) return const SizedBox.shrink();
    final items = _window();
    return Padding(
      padding: const EdgeInsets.fromLTRB(8, 8, 8, 18),
      child: Wrap(
        alignment: WrapAlignment.center,
        crossAxisAlignment: WrapCrossAlignment.center,
        spacing: 6,
        runSpacing: 8,
        children: [
          _arrow(
            icon: Icons.chevron_left_rounded,
            enabled: currentPage > 1,
            onTap: () => onPageSelected(currentPage - 1),
          ),
          for (final n in items)
            if (n == null)
              const SizedBox(
                width: 28,
                child: Text(
                  '…',
                  textAlign: TextAlign.center,
                  style: TextStyle(color: AppColors.muted),
                ),
              )
            else
              _pageButton(n),
          _arrow(
            icon: Icons.chevron_right_rounded,
            enabled: currentPage < totalPages,
            onTap: () => onPageSelected(currentPage + 1),
          ),
        ],
      ),
    );
  }

  Widget _pageButton(int page) {
    final selected = page == currentPage;
    return InkWell(
      onTap: selected ? null : () => onPageSelected(page),
      borderRadius: BorderRadius.circular(10),
      child: Ink(
        width: 36,
        height: 36,
        decoration: BoxDecoration(
          color: selected ? AppColors.red : Colors.white,
          borderRadius: BorderRadius.circular(10),
          border: Border.all(
            color: selected ? AppColors.red : AppColors.line,
          ),
        ),
        child: Center(
          child: Text(
            '$page',
            style: TextStyle(
              fontSize: 13,
              fontWeight: FontWeight.w600,
              color: selected ? Colors.white : AppColors.ink,
            ),
          ),
        ),
      ),
    );
  }

  Widget _arrow({
    required IconData icon,
    required bool enabled,
    required VoidCallback onTap,
  }) {
    return InkWell(
      onTap: enabled ? onTap : null,
      borderRadius: BorderRadius.circular(10),
      child: Ink(
        width: 36,
        height: 36,
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(10),
          border: Border.all(color: AppColors.line),
        ),
        child: Icon(
          icon,
          size: 20,
          color: enabled ? AppColors.ink : AppColors.line,
        ),
      ),
    );
  }
}
