import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../l10n/l10n.dart';
import '../models/cart.dart';
import '../models/paginated.dart';
import '../services/api_client.dart';
import '../utils/formatters.dart';
import '../utils/ui.dart';
import '../widgets/pagination_bar.dart';
import '../widgets/states.dart';

class AdminOrdersScreen extends StatefulWidget {
  const AdminOrdersScreen({super.key});

  @override
  State<AdminOrdersScreen> createState() => _AdminOrdersScreenState();
}

class _AdminOrdersScreenState extends State<AdminOrdersScreen> {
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
            '/admin/orders/',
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

  Future<void> _changeStatus(Cart order, int status) async {
    try {
      await context.read<ApiClient>().patch(
            '/admin/orders/${order.id}/',
            body: {'status': status},
          );
      if (mounted) await _load(reset: true);
    } on ApiException catch (error) {
      if (mounted) showAppSnack(context, error.message, error: true);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.white,
      appBar: AppBar(
        title: Text(context.tr('ordersSection')),
        actions: [
          IconButton(
            tooltip: context.tr('retry'),
            onPressed: _loading ? null : () => _load(reset: true),
            icon: const Icon(Icons.refresh_rounded),
          ),
        ],
      ),
      body: _buildBody(context),
    );
  }

  Widget _buildBody(BuildContext context) {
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
        title: context.tr('empty'),
      );
    }

    final currency = context.tr('currency');
    return ListView.separated(
      physics: const AlwaysScrollableScrollPhysics(),
      padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
      itemCount: _orders.length + 1,
      separatorBuilder: (_, __) => const SizedBox(height: 8),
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
        return Card(
          child: ListTile(
            title: Text(order.code.toUpperCase()),
            subtitle: Text(
              '${order.statusDisplay} · '
              '${formatPrice(order.cartTotalPrice, currency)}',
            ),
            trailing: PopupMenuButton<int>(
              tooltip: context.tr('changeOrderStatus'),
              onSelected: (value) => _changeStatus(order, value),
              itemBuilder: (ctx) => [
                PopupMenuItem(
                  value: 2,
                  child: Text(ctx.tr('statusPreparing')),
                ),
                PopupMenuItem(
                  value: 3,
                  child: Text(ctx.tr('statusOnWay')),
                ),
                PopupMenuItem(
                  value: 4,
                  child: Text(ctx.tr('statusDelivered')),
                ),
                PopupMenuItem(
                  value: 5,
                  child: Text(ctx.tr('statusReturned')),
                ),
              ],
            ),
          ),
        );
      },
    );
  }
}
