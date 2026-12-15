import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../l10n/l10n.dart';
import '../models/paginated.dart';
import '../models/product.dart';
import '../providers/wishlist_provider.dart';
import '../screens/product_detail_screen.dart';
import '../services/api_client.dart';
import '../theme/app_theme.dart';
import '../utils/actions.dart';
import '../utils/ui.dart';
import 'pagination_bar.dart';
import 'product_card.dart';
import 'states.dart';

class ProductFeed extends StatefulWidget {
  const ProductFeed({
    super.key,
    this.categoryId,
    this.query = '',
    this.ordering = '-created_at',
    this.padding = const EdgeInsets.fromLTRB(16, 0, 16, 20),
  });

  final int? categoryId;
  final String query;
  final String ordering;
  final EdgeInsets padding;

  @override
  State<ProductFeed> createState() => _ProductFeedState();
}

class _ProductFeedState extends State<ProductFeed> {
  final ScrollController _scrollController = ScrollController();
  final List<Product> _items = [];

  bool _loading = true;
  int _page = 1;
  int _totalPages = 1;
  int _requestId = 0;
  String? _error;

  static const int _pageSize = 20;

  @override
  void initState() {
    super.initState();
    _load(reset: true);
  }

  @override
  void didUpdateWidget(covariant ProductFeed oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.categoryId != widget.categoryId ||
        oldWidget.query != widget.query ||
        oldWidget.ordering != widget.ordering) {
      _load(reset: true);
    }
  }

  @override
  void dispose() {
    _scrollController.dispose();
    super.dispose();
  }

  Future<void> _load({bool reset = false, int? page}) async {
    final requestId = ++_requestId;
    final targetPage = reset ? 1 : (page ?? _page);
    setState(() {
      _loading = true;
      _error = null;
    });

    try {
      final data = await context.read<ApiClient>().get(
        '/products/',
        query: {
          'page': targetPage,
          'ordering': widget.ordering,
          if (widget.query.trim().isNotEmpty) 'q': widget.query.trim(),
          if (widget.categoryId != null) 'category': widget.categoryId,
        },
      );
      if (!mounted || requestId != _requestId) {
        return;
      }
      final parsed = Paginated<Product>.fromJson(
        data,
        (json) => Product.fromJson(json),
      );
      final totalPages = parsed.count <= 0
          ? 1
          : ((parsed.count + _pageSize - 1) ~/ _pageSize);
      setState(() {
        _items
          ..clear()
          ..addAll(parsed.results);
        _page = targetPage;
        _totalPages = totalPages < 1 ? 1 : totalPages;
        _error = null;
      });
    } on ApiException catch (error) {
      if (mounted && requestId == _requestId) {
        setState(() => _error = error.message);
        showAppSnack(context, error.message, error: true);
      }
    } finally {
      if (mounted && requestId == _requestId) {
        setState(() {
          _loading = false;
        });
      }
    }
  }

  void _goToPage(int page) {
    if (page < 1 || page > _totalPages || page == _page) return;
    _load(page: page);
    if (_scrollController.hasClients) {
      _scrollController.animateTo(
        0,
        duration: const Duration(milliseconds: 250),
        curve: Curves.easeOut,
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_loading && _items.isEmpty) {
      return const AppLoader();
    }
    if (_error != null && _items.isEmpty) {
      return ErrorView(
        message: _error!,
        retryLabel: context.tr('retry'),
        onRetry: () => _load(reset: true),
      );
    }
    if (_items.isEmpty) {
      return EmptyState(
        icon: Icons.search_off_rounded,
        title: context.tr('noProducts'),
      );
    }

    final wishlist = context.watch<WishlistProvider>();
    final width = MediaQuery.sizeOf(context).width;
    final columns = width >= 900 ? 4 : (width >= 640 ? 3 : 2);

    return RefreshIndicator(
      color: AppColors.red,
      onRefresh: () => _load(reset: true),
      child: CustomScrollView(
        controller: _scrollController,
        physics: const AlwaysScrollableScrollPhysics(),
        slivers: [
          SliverPadding(
            padding: widget.padding,
            sliver: SliverGrid(
              gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
                crossAxisCount: columns,
                crossAxisSpacing: 10,
                mainAxisSpacing: 10,
                childAspectRatio: 0.63,
              ),
              delegate: SliverChildBuilderDelegate(
                (context, index) {
                  final product = _items[index];
                  return ProductCard(
                    product: product,
                    onTap: () => Navigator.of(context).push(
                      MaterialPageRoute(
                        builder: (_) => ProductDetailScreen(product: product),
                      ),
                    ),
                    onAdd: () => addProductToCart(context, product),
                    isFavorite: wishlist.contains(product.code),
                    onFavorite: () => toggleProductWishlist(context, product),
                  );
                },
                childCount: _items.length,
              ),
            ),
          ),
          SliverToBoxAdapter(
            child: _loading
                ? const Padding(
                    padding: EdgeInsets.symmetric(vertical: 12),
                    child: AppLoader(size: 22),
                  )
                : PaginationBar(
                    currentPage: _page,
                    totalPages: _totalPages,
                    onPageSelected: _goToPage,
                  ),
          ),
        ],
      ),
    );
  }
}
