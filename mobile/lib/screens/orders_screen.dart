import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../l10n/l10n.dart';
import '../models/cart.dart';
import '../models/paginated.dart';
import '../services/api_client.dart';
import '../theme/app_theme.dart';
import '../utils/formatters.dart';
import '../widgets/pagination_bar.dart';
import '../widgets/states.dart';
import '../widgets/status_chip.dart';
import 'order_detail_screen.dart';

class OrdersScreen extends StatefulWidget {
  const OrdersScreen({super.key});

  @override
  State<OrdersScreen> createState() => _OrdersScreenState();
}

class _OrdersScreenState extends State<OrdersScreen> {
  final List<Cart> _orders = [];
  static const int _pageSize = 20;

  bool _loading = true;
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
        '/orders/',
        query: {'page': targetPage},
      );
      final parsed = Paginated<Cart>.fromJson(
        data,
        (json) => Cart.fromJson(json),
      );
      if (!mounted) return;
      final totalPages = parsed.count <= 0
          ? 1
          : ((parsed.count + _pageSize - 1) ~/ _pageSize);
      setState(() {
        _orders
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

  @override
  Widget build(BuildContext context) {
    final currency = context.tr('currency');
    return Scaffold(
      backgroundColor: Colors.white,
      appBar: AppBar(
        title: Text(context.tr('myOrders'), style: AppText.display(size: 18)),
      ),
      body: _buildBody(context, currency),
    );
  }

  Widget _buildBody(BuildContext context, String currency) {
    if (_loading && _orders.isEmpty) {
      return const AppLoader();
    }
    if (_error != null && _orders.isEmpty) {
      return ErrorView(
        message: _error!,
        retryLabel: context.tr('retry'),
        onRetry: () => _load(reset: true),
      );
    }
    if (_orders.isEmpty) {
      return EmptyState(
        icon: Icons.receipt_long_outlined,
        title: context.tr('noOrders'),
      );
    }

    return RefreshIndicator(
      color: AppColors.red,
      onRefresh: () => _load(reset: true),
      child: ListView.separated(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.fromLTRB(16, 10, 16, 24),
        itemCount: _orders.length + 1,
        separatorBuilder: (_, index) =>
            index >= _orders.length - 1 ? const SizedBox.shrink() : const SizedBox(height: 10),
        itemBuilder: (context, index) {
          if (index >= _orders.length) {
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
          final order = _orders[index];
          return Material(
            color: Colors.white,
            borderRadius: BorderRadius.circular(14),
            child: InkWell(
              onTap: () {
                Navigator.of(context).push(
                  MaterialPageRoute(
                    builder: (_) => OrderDetailScreen(order: order),
                  ),
                );
              },
              borderRadius: BorderRadius.circular(14),
              child: Ink(
                padding: const EdgeInsets.all(14),
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(14),
                  border: Border.all(color: AppColors.line),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Expanded(
                          child: Text(
                            order.code.toUpperCase(),
                            style: AppText.body(
                              size: 13,
                              weight: FontWeight.w600,
                            ),
                          ),
                        ),
                        StatusChip(status: order.status, label: order.statusDisplay),
                      ],
                    ),
                    const SizedBox(height: 8),
                    Text(
                      formatDate(order.date),
                      style: AppText.body(size: 12, color: AppColors.muted),
                    ),
                    const SizedBox(height: 10),
                    Row(
                      children: [
                        Text(
                          '${context.tr('total')}: ${formatPrice(order.cartTotalPrice, currency)}',
                          style: AppText.body(size: 13, weight: FontWeight.w600),
                        ),
                        const Spacer(),
                        Icon(
                          Icons.arrow_forward_ios_rounded,
                          size: 14,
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
