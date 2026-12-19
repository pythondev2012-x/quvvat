import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../l10n/l10n.dart';
import '../models/paginated.dart';
import '../models/product.dart';
import '../services/api_client.dart';
import '../utils/formatters.dart';
import '../widgets/pagination_bar.dart';
import '../widgets/states.dart';
import 'add_product_screen.dart';
import 'enter_product_screen.dart';

class AdminProductsScreen extends StatefulWidget {
  const AdminProductsScreen({super.key});

  @override
  State<AdminProductsScreen> createState() => _AdminProductsScreenState();
}

class _AdminProductsScreenState extends State<AdminProductsScreen> {
  final List<Product> _products = [];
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
            '/admin/products/',
            query: {'page': targetPage},
          );
      final parsed = Paginated<Product>.fromJson(
        data,
        (json) => Product.fromJson(json),
      );
      if (!mounted) return;
      final totalPages = parsed.count <= 0
          ? 1
          : ((parsed.count + _pageSize - 1) ~/ _pageSize);
      setState(() {
        _products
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

  Future<void> _openForm(Widget screen) async {
    await Navigator.of(context).push(
      MaterialPageRoute(builder: (_) => screen),
    );
    if (mounted) _load(reset: true);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.white,
      appBar: AppBar(
        title: Text(context.tr('productsWindow')),
        actions: [
          IconButton(
            tooltip: context.tr('addNewProduct'),
            onPressed: () => _openForm(const AddProductScreen()),
            icon: const Icon(Icons.add_rounded),
          ),
          IconButton(
            tooltip: context.tr('enterProduct'),
            onPressed: () => _openForm(const EnterProductScreen()),
            icon: const Icon(Icons.input_rounded),
          ),
        ],
      ),
      body: _buildBody(context),
    );
  }

  Widget _buildBody(BuildContext context) {
    if (_loading && _products.isEmpty) {
      return const AppLoader();
    }
    if (_error != null && _products.isEmpty) {
      return ErrorView(
        message: _error!,
        retryLabel: context.tr('retry'),
        onRetry: () => _load(reset: true),
      );
    }
    if (_products.isEmpty) {
      return EmptyState(
        icon: Icons.inventory_2_outlined,
        title: context.tr('empty'),
      );
    }

    final currency = context.tr('currency');
    return ListView.separated(
      padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
      itemCount: _products.length + 1,
      separatorBuilder: (_, __) => const SizedBox(height: 8),
      itemBuilder: (context, index) {
        if (index >= _products.length) {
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
        final product = _products[index];
        return Card(
          child: ListTile(
            title: Text(product.displayName),
            subtitle: Text(
              '${formatPrice(product.finalPrice, currency)} · ${product.count}',
            ),
            trailing: const Icon(Icons.chevron_right_rounded),
            onTap: () => _openForm(AddProductScreen(product: product)),
          ),
        );
      },
    );
  }
}
