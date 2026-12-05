import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../l10n/l10n.dart';
import '../services/api_client.dart';
import '../theme/app_theme.dart';
import '../utils/formatters.dart';
import '../utils/ui.dart';
import '../widgets/states.dart';

class AnalyticsScreen extends StatefulWidget {
  const AnalyticsScreen({super.key});

  @override
  State<AnalyticsScreen> createState() => _AnalyticsScreenState();
}

class _AnalyticsScreenState extends State<AnalyticsScreen> {
  final List<DailyStat> _dailyStats = [];
  final List<PaymentStat> _paymentStats = [];
  final List<TopProduct> _topProductsList = [];

  bool _loading = true;
  String? _error;
  int? _selectedYear;
  int? _selectedMonth;

  RevenueData? _revenue;
  SalesCount? _salesCount;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });

    try {
      final query = <String, dynamic>{};
      if (_selectedYear != null) query['year'] = _selectedYear.toString();
      if (_selectedMonth != null) query['month'] = _selectedMonth.toString();

      final data = await context.read<ApiClient>().get(
        '/analytics/',
        query: query,
      );

      if (!mounted) return;

      setState(() {
        _revenue = RevenueData.fromJson(data['revenue']);
        _salesCount = SalesCount.fromJson(data['sales_count']);
        _dailyStats.clear();
        _paymentStats.clear();
        _topProductsList.clear();

        for (final item in data['daily_stats']) {
          _dailyStats.add(DailyStat.fromJson(item));
        }
        for (final item in data['payment_breakdown']) {
          _paymentStats.add(PaymentStat.fromJson(item));
        }
        for (final item in data['top_products']) {
          _topProductsList.add(TopProduct.fromJson(item));
        }
      });
    } on ApiException catch (error) {
      if (mounted) {
        setState(() => _error = error.message);
      }
    } finally {
      if (mounted) {
        setState(() => _loading = false);
      }
    }
  }

  void _changePeriod(int? year, int? month) {
    setState(() {
      _selectedYear = year;
      _selectedMonth = month;
    });
    _load();
  }

  @override
  Widget build(BuildContext context) {
    final currency = context.tr('currency');
    return Scaffold(
      backgroundColor: Colors.white,
      appBar: AppBar(
        title: Text(context.tr('analyticsTitle'), style: AppText.display(size: 18)),
        actions: [
          IconButton(
            icon: const Icon(Icons.calendar_today_rounded),
            onPressed: () => _showPeriodPicker(context),
          ),
        ],
      ),
      body: _buildBody(context, currency),
    );
  }

  Widget _buildBody(BuildContext context, String currency) {
    if (_loading) {
      return const AppLoader();
    }
    if (_error != null) {
      return ErrorView(
        message: _error!,
        retryLabel: context.tr('retry'),
        onRetry: _load,
      );
    }

    return RefreshIndicator(
      color: AppColors.red,
      onRefresh: _load,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          _periodInfo(context),
          const SizedBox(height: 20),
          _revenueCards(context, currency),
          const SizedBox(height: 20),
          _paymentBreakdown(context, currency),
          const SizedBox(height: 20),
          _topProducts(context, currency),
          const SizedBox(height: 20),
          _dailyStatsTable(context, currency),
        ],
      ),
    );
  }

  Widget _periodInfo(BuildContext context) {
    return Center(
      child: Chip(
        label: Text(
          _selectedYear != null && _selectedMonth != null
              ? '$_selectedYear-${_selectedMonth.toString().padLeft(2, '0')}'
              : context.tr('currentMonth'),
        ),
      ),
    );
  }

  Widget _revenueCards(BuildContext context, String currency) {
    return Column(
      children: [
        _StatCard(
          title: context.tr('totalRevenue'),
          value: formatPrice(_revenue?.total ?? 0, currency),
          subtitle: context.tr('posPlusOnline'),
        ),
        const SizedBox(height: 12),
        Row(
          children: [
            Expanded(
              child: _StatCard(
                title: context.tr('posRevenue'),
                value: formatPrice(_revenue?.pos ?? 0, currency),
                subtitle: '${_salesCount?.pos ?? 0} ${context.tr('sales')}',
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: _StatCard(
                title: context.tr('onlineRevenue'),
                value: formatPrice(_revenue?.online ?? 0, currency),
                subtitle: '${_salesCount?.online ?? 0} ${context.tr('orders')}',
              ),
            ),
          ],
        ),
      ],
    );
  }

  Widget _paymentBreakdown(BuildContext context, String currency) {
    return Card(
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: BorderSide(color: AppColors.line),
      ),
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              context.tr('paymentBreakdown'),
              style: AppText.display(size: 17),
            ),
            const SizedBox(height: 20),
            if (_paymentStats.isEmpty)
              Center(
                child: Column(
                  children: [
                    Icon(
                      Icons.bar_chart_outlined,
                      size: 48,
                      color: AppColors.muted.withValues(alpha: 0.3),
                    ),
                    const SizedBox(height: 12),
                    Text(
                      context.tr('noData'),
                      style: AppText.body(color: AppColors.muted),
                    ),
                  ],
                ),
              )
            else
              ..._paymentStats.map((stat) {
                final total = _revenue?.pos ?? 1;
                final percent = total > 0 ? (stat.total / total * 100) : 0;
                return Padding(
                  padding: const EdgeInsets.only(bottom: 16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Text(
                            stat.label,
                            style: AppText.body(weight: FontWeight.w600),
                          ),
                          Text(
                            '${formatPrice(stat.total, currency)} (${stat.count})',
                            style: AppText.body(size: 13, color: AppColors.muted),
                          ),
                        ],
                      ),
                      const SizedBox(height: 8),
                      ClipRRect(
                        borderRadius: BorderRadius.circular(6),
                        child: LinearProgressIndicator(
                          value: percent / 100,
                          backgroundColor: AppColors.line,
                          valueColor: const AlwaysStoppedAnimation<Color>(AppColors.red),
                          minHeight: 10,
                        ),
                      ),
                    ],
                  ),
                );
              }),
          ],
        ),
      ),
    );
  }

  Widget _topProducts(BuildContext context, String currency) {
    return Card(
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: BorderSide(color: AppColors.line),
      ),
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              context.tr('topProducts'),
              style: AppText.display(size: 17),
            ),
            const SizedBox(height: 20),
            if (_topProductsList.isEmpty)
              Center(
                child: Column(
                  children: [
                    Icon(
                      Icons.emoji_events_outlined,
                      size: 48,
                      color: AppColors.muted.withValues(alpha: 0.3),
                    ),
                    const SizedBox(height: 12),
                    Text(
                      context.tr('noData'),
                      style: AppText.body(color: AppColors.muted),
                    ),
                  ],
                ),
              )
            else
              ..._topProductsList.map((product) {
                return Padding(
                  padding: const EdgeInsets.only(bottom: 16),
                  child: Row(
                    children: [
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              product.name,
                              style: AppText.body(weight: FontWeight.w600),
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                            ),
                            const SizedBox(height: 4),
                            Text(
                              '${product.sold} ${context.tr('sold')}',
                              style: AppText.body(size: 13, color: AppColors.muted),
                            ),
                          ],
                        ),
                      ),
                      const SizedBox(width: 12),
                      Text(
                        formatPrice(product.revenue, currency),
                        style: AppText.body(
                          weight: FontWeight.w700,
                          color: AppColors.red,
                          size: 15,
                        ),
                      ),
                    ],
                  ),
                );
              }),
          ],
        ),
      ),
    );
  }

  Widget _dailyStatsTable(BuildContext context, String currency) {
    return Card(
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: BorderSide(color: AppColors.line),
      ),
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              context.tr('dailyStats'),
              style: AppText.display(size: 17),
            ),
            const SizedBox(height: 20),
            if (_dailyStats.isEmpty)
              Center(
                child: Column(
                  children: [
                    Icon(
                      Icons.calendar_today_outlined,
                      size: 48,
                      color: AppColors.muted.withValues(alpha: 0.3),
                    ),
                    const SizedBox(height: 12),
                    Text(
                      context.tr('noData'),
                      style: AppText.body(color: AppColors.muted),
                    ),
                  ],
                ),
              )
            else
              Table(
                columnWidths: const {
                  0: FlexColumnWidth(1),
                  1: FlexColumnWidth(1),
                  2: FlexColumnWidth(1),
                  3: FlexColumnWidth(1),
                },
                children: [
                  TableRow(
                    decoration: BoxDecoration(color: AppColors.line.withValues(alpha: 0.3)),
                    children: [
                      _TableCell(text: context.tr('date'), isHeader: true),
                      _TableCell(text: context.tr('pos'), isHeader: true),
                      _TableCell(text: context.tr('online'), isHeader: true),
                      _TableCell(text: context.tr('totalSum'), isHeader: true),
                    ],
                  ),
                  ..._dailyStats.map((day) => TableRow(
                    children: [
                      _TableCell(text: formatDateShort(day.date)),
                      _TableCell(text: formatPrice(day.posRevenue, currency)),
                      _TableCell(text: formatPrice(day.onlineRevenue, currency)),
                      _TableCell(
                        text: formatPrice(day.totalRevenue, currency),
                        isBold: true,
                      ),
                    ],
                  )),
                ],
              ),
          ],
        ),
      ),
    );
  }

  Future<void> _showPeriodPicker(BuildContext context) async {
    final now = DateTime.now();
    final selectedYear = await showDialog<int>(
      context: context,
      builder: (context) => _YearPickerDialog(
        initialYear: _selectedYear ?? now.year,
      ),
    );

    if (selectedYear == null || !mounted) return;

    final selectedMonth = await showDialog<int>(
      context: context,
      builder: (context) => _MonthPickerDialog(
        initialMonth: _selectedMonth ?? now.month,
      ),
    );

    if (selectedMonth == null || !mounted) return;

    _changePeriod(selectedYear, selectedMonth);
  }
}

class _StatCard extends StatelessWidget {
  final String title;
  final String value;
  final String subtitle;

  const _StatCard({
    required this.title,
    required this.value,
    required this.subtitle,
  });

  @override
  Widget build(BuildContext context) {
    return Card(
      elevation: 0,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              title,
              style: AppText.body(size: 12, color: AppColors.muted),
            ),
            const SizedBox(height: 8),
            Text(
              value,
              style: AppText.display(size: 20),
            ),
            const SizedBox(height: 4),
            Text(
              subtitle,
              style: AppText.body(size: 11, color: AppColors.muted),
            ),
          ],
        ),
      ),
    );
  }
}

class _TableCell extends StatelessWidget {
  final String text;
  final bool isHeader;
  final bool isBold;

  const _TableCell({
    required this.text,
    this.isHeader = false,
    this.isBold = false,
  });

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8),
      child: Text(
        text,
        style: AppText.body(
          size: 12,
          weight: isHeader || isBold ? FontWeight.w600 : FontWeight.normal,
          color: isHeader ? AppColors.muted : AppColors.ink,
        ),
        textAlign: TextAlign.center,
      ),
    );
  }
}

class _YearPickerDialog extends StatelessWidget {
  final int initialYear;

  const _YearPickerDialog({required this.initialYear});

  @override
  Widget build(BuildContext context) {
    final currentYear = DateTime.now().year;
    return AlertDialog(
      title: const Text('Yilni tanlang'),
      content: SizedBox(
        width: 200,
        height: 300,
        child: ListView.builder(
          itemCount: 5,
          itemBuilder: (context, index) {
            final year = currentYear - index;
            return ListTile(
              title: Text(year.toString()),
              onTap: () => Navigator.of(context).pop(year),
              selected: year == initialYear,
            );
          },
        ),
      ),
    );
  }
}

class _MonthPickerDialog extends StatelessWidget {
  final int initialMonth;

  const _MonthPickerDialog({required this.initialMonth});

  @override
  Widget build(BuildContext context) {
    const months = [
      'Yanvar', 'Fevral', 'Mart', 'Aprel', 'May', 'Iyun',
      'Iyul', 'Avgust', 'Sentabr', 'Oktabr', 'Noyabr', 'Dekabr',
    ];
    return AlertDialog(
      title: const Text('Oyni tanlang'),
      content: SizedBox(
        width: 200,
        height: 300,
        child: ListView.builder(
          itemCount: 12,
          itemBuilder: (context, index) {
            return ListTile(
              title: Text(months[index]),
              onTap: () => Navigator.of(context).pop(index + 1),
              selected: index + 1 == initialMonth,
            );
          },
        ),
      ),
    );
  }
}

// Data models
class RevenueData {
  final double pos;
  final double online;
  final double total;

  RevenueData({required this.pos, required this.online, required this.total});

  factory RevenueData.fromJson(Map<String, dynamic> json) => RevenueData(
        pos: (json['pos'] ?? 0).toDouble(),
        online: (json['online'] ?? 0).toDouble(),
        total: (json['total'] ?? 0).toDouble(),
      );
}

class SalesCount {
  final int pos;
  final int online;
  final int total;

  SalesCount({required this.pos, required this.online, required this.total});

  factory SalesCount.fromJson(Map<String, dynamic> json) => SalesCount(
        pos: json['pos'] ?? 0,
        online: json['online'] ?? 0,
        total: json['total'] ?? 0,
      );
}

class DailyStat {
  final String date;
  final double posRevenue;
  final double onlineRevenue;
  final double totalRevenue;

  DailyStat({
    required this.date,
    required this.posRevenue,
    required this.onlineRevenue,
    required this.totalRevenue,
  });

  factory DailyStat.fromJson(Map<String, dynamic> json) => DailyStat(
        date: json['date'] ?? '',
        posRevenue: (json['pos_revenue'] ?? 0).toDouble(),
        onlineRevenue: (json['online_revenue'] ?? 0).toDouble(),
        totalRevenue: (json['total_revenue'] ?? 0).toDouble(),
      );
}

class PaymentStat {
  final String type;
  final String label;
  final int count;
  final double total;

  PaymentStat({
    required this.type,
    required this.label,
    required this.count,
    required this.total,
  });

  factory PaymentStat.fromJson(Map<String, dynamic> json) => PaymentStat(
        type: json['type'] ?? '',
        label: json['label'] ?? '',
        count: json['count'] ?? 0,
        total: (json['total'] ?? 0).toDouble(),
      );
}

class TopProduct {
  final String name;
  final String barcode;
  final int sold;
  final double revenue;

  TopProduct({
    required this.name,
    required this.barcode,
    required this.sold,
    required this.revenue,
  });

  factory TopProduct.fromJson(Map<String, dynamic> json) => TopProduct(
        name: json['name'] ?? '',
        barcode: json['barcode'] ?? '',
        sold: json['sold'] ?? 0,
        revenue: (json['revenue'] ?? 0).toDouble(),
      );
}
