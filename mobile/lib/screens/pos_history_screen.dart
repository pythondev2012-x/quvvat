import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../l10n/l10n.dart';
import '../models/paginated.dart';
import '../models/pos.dart';
import '../services/api_client.dart';
import '../theme/app_theme.dart';
import '../utils/formatters.dart';
import '../widgets/pagination_bar.dart';
import '../widgets/states.dart';
import 'pos_screen.dart';

/// So'nggi POS sotuvlari ro'yxati. Chekni ko'rish uchun sotuvga bosing.
class PosHistoryScreen extends StatefulWidget {
  const PosHistoryScreen({super.key});

  @override
  State<PosHistoryScreen> createState() => _PosHistoryScreenState();
}

class _PosHistoryScreenState extends State<PosHistoryScreen> {
  final List<PosSale> _sales = [];
  static const int _pageSize = 20;

  bool _loading = true;
  bool _todayOnly = false;
  int _page = 1;
  int _totalPages = 1;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load(reset: true);
  }

  Future<void> _load({bool reset = false, int? page}) async {
    final targetPage = reset ? 1 : (page ?? _page);
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final data = await context.read<ApiClient>().get(
        '/pos/sales/',
        query: {
          'page': targetPage,
          if (_todayOnly) 'today': 1,
        },
      );
      final parsed = Paginated<PosSale>.fromJson(
        data,
        (json) => PosSale.fromJson(json),
      );
      if (!mounted) return;
      final totalPages = parsed.count <= 0
          ? 1
          : ((parsed.count + _pageSize - 1) ~/ _pageSize);
      setState(() {
        _sales
          ..clear()
          ..addAll(parsed.results);
        _page = targetPage;
        _totalPages = totalPages < 1 ? 1 : totalPages;
      });
    } on ApiException catch (error) {
      if (mounted) setState(() => _error = error.message);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  void _goToPage(int page) {
    if (page < 1 || page > _totalPages || page == _page) return;
    _load(page: page);
  }

  void _setToday(bool today) {
    if (_todayOnly == today) return;
    setState(() {
      _todayOnly = today;
      _page = 1;
      _totalPages = 1;
    });
    _load(reset: true);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.white,
      appBar: AppBar(
        title: Text(
          context.tr('posHistory'),
          style: AppText.display(size: 18),
        ),
        actions: [
          IconButton(
            tooltip: context.tr('retry'),
            onPressed: _loading ? null : () => _load(reset: true),
            icon: const Icon(Icons.refresh_rounded),
          ),
        ],
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 8, 16, 4),
            child: Row(
              children: [
                ChoiceChip(
                  label: Text(context.tr('posToday')),
                  selected: _todayOnly,
                  showCheckmark: false,
                  onSelected: (_) => _setToday(true),
                ),
                const SizedBox(width: 8),
                ChoiceChip(
                  label: Text(context.tr('posAllTime')),
                  selected: !_todayOnly,
                  showCheckmark: false,
                  onSelected: (_) => _setToday(false),
                ),
              ],
            ),
          ),
          Expanded(child: _buildBody(context)),
        ],
      ),
    );
  }

  Widget _buildBody(BuildContext context) {
    if (_loading && _sales.isEmpty) {
      return const AppLoader();
    }
    if (_error != null && _sales.isEmpty) {
      return ErrorView(
        message: _error!,
        retryLabel: context.tr('retry'),
        onRetry: () => _load(reset: true),
      );
    }
    if (_sales.isEmpty) {
      return EmptyState(
        icon: Icons.receipt_long_outlined,
        title: context.tr('posNoSales'),
      );
    }

    final currency = context.tr('currency');
    return RefreshIndicator(
      color: AppColors.red,
      onRefresh: () => _load(reset: true),
      child: ListView.separated(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.fromLTRB(16, 6, 16, 24),
        itemCount: _sales.length + 1,
        separatorBuilder: (_, index) =>
            index >= _sales.length - 1 ? const SizedBox.shrink() : const SizedBox(height: 8),
        itemBuilder: (context, index) {
          if (index >= _sales.length) {
            return _loading
                ? const Padding(
                    padding: EdgeInsets.symmetric(vertical: 12),
                    child: AppLoader(size: 22),
                  )
                : PaginationBar(
                    currentPage: _page,
                    totalPages: _totalPages,
                    onPageSelected: _goToPage,
                  );
          }
          final sale = _sales[index];
          return Material(
            color: Colors.white,
            borderRadius: BorderRadius.circular(14),
            child: InkWell(
              borderRadius: BorderRadius.circular(14),
              onTap: () => showSaleReceipt(context, sale),
              child: Ink(
                padding: const EdgeInsets.all(13),
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(14),
                  border: Border.all(color: AppColors.line),
                ),
                child: Row(
                  children: [
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            '#${shortCode(sale.code).toUpperCase()}',
                            style: AppText.body(
                              size: 13,
                              weight: FontWeight.w700,
                            ),
                          ),
                          const SizedBox(height: 4),
                          Text(
                            formatDate(sale.createdAt),
                            style: AppText.body(
                              size: 11,
                              color: AppColors.muted,
                            ),
                          ),
                          const SizedBox(height: 6),
                          Text(
                            '${sale.paymentLabel} · '
                            '${sale.items.length} ${context.tr('itemCount')}',
                            style: AppText.body(
                              size: 11,
                              color: AppColors.muted,
                            ),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(width: 10),
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.end,
                      children: [
                        Text(
                          formatPrice(sale.total, currency),
                          style: AppText.body(
                            size: 14,
                            weight: FontWeight.w700,
                          ),
                        ),
                        const SizedBox(height: 4),
                        const Icon(
                          Icons.chevron_right_rounded,
                          size: 18,
                          color: AppColors.muted,
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
          );
        },
      ),
    );
  }
}
