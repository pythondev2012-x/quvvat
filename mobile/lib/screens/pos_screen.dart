import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:mobile_scanner/mobile_scanner.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';

import '../l10n/l10n.dart';
import '../models/pos.dart';
import '../providers/auth_provider.dart';
import '../services/api_client.dart';
import '../theme/app_theme.dart';
import '../utils/formatters.dart';
import '../utils/parsers.dart';
import '../utils/ui.dart';
import '../widgets/app_image.dart';
import '../widgets/quantity_stepper.dart';
import '../widgets/states.dart';
import 'pos_history_screen.dart';

/// Mobil POS: shtrix-kod skanerlash, savat va sotuvni yakunlash.
class PosScreen extends StatefulWidget {
  const PosScreen({super.key});

  @override
  State<PosScreen> createState() => _PosScreenState();
}

class _PosScreenState extends State<PosScreen> {
  final TextEditingController _barcodeController = TextEditingController();
  final FocusNode _barcodeFocus = FocusNode();
  final List<CartLine> _lines = [];

  final MobileScannerController _scanner = MobileScannerController(
    formats: const [
      BarcodeFormat.ean13,
      BarcodeFormat.ean8,
      BarcodeFormat.upcA,
      BarcodeFormat.upcE,
      BarcodeFormat.code128,
      BarcodeFormat.code39,
    ],
    detectionSpeed: DetectionSpeed.noDuplicates,
  );

  String _paymentType = 'cash';
  bool _scannerPaused = false;
  bool _historyOpen = false;
  bool _torchOn = false;
  bool _busy = false;
  bool _resolving = false;
  String? _lastBarcode;
  DateTime? _lastScanAt;

  @override
  void dispose() {
    _barcodeController.dispose();
    _barcodeFocus.dispose();
    _scanner.dispose();
    super.dispose();
  }

  double get _total =>
      _lines.fold(0, (sum, line) => sum + line.total);

  int get _itemCount => _lines.fold(0, (sum, line) => sum + line.count);

  void _onDetect(BarcodeCapture capture) {
    if (_scannerPaused || _resolving || _busy) {
      return;
    }
    String? raw;
    for (final barcode in capture.barcodes) {
      final value = barcode.rawValue?.trim();
      if (value != null && value.isNotEmpty) {
        raw = value;
        break;
      }
    }
    if (raw == null) {
      return;
    }
    final now = DateTime.now();
    if (_lastBarcode == raw &&
        _lastScanAt != null &&
        now.difference(_lastScanAt!) < const Duration(seconds: 2)) {
      return;
    }
    _lastBarcode = raw;
    _lastScanAt = now;
    _lookupBarcode(raw);
  }

  Future<void> _lookupBarcode(String raw) async {
    final barcode = raw.trim();
    if (barcode.isEmpty) {
      return;
    }
    _resolving = true;
    try {
      final data = await context.read<ApiClient>().post(
        '/pos/scan/',
        body: {'barcode': barcode},
      );
      if (!mounted) {
        return;
      }
      _addProduct(PosProduct.fromJson(asMap(data)));
    } on ApiException catch (error) {
      if (mounted) {
        showAppSnack(context, error.message, error: true);
      }
    } finally {
      _resolving = false;
    }
  }

  void _addProduct(PosProduct product) {
    final index = _lines.indexWhere((line) => line.product.id == product.id);
    if (index >= 0) {
      final line = _lines[index];
      if (line.count >= line.product.count) {
        showAppSnack(context, context.tr('posMaxStock'), error: true);
        return;
      }
      setState(() => line.count += 1);
    } else {
      if (product.count <= 0) {
        showAppSnack(context, context.tr('posOutOfStock'), error: true);
        return;
      }
      setState(() => _lines.insert(0, CartLine(product: product, count: 1)));
    }
    HapticFeedback.selectionClick();
  }

  void _submitManualBarcode(String value) {
    final barcode = value.trim();
    if (barcode.isEmpty) {
      return;
    }
    _barcodeController.clear();
    _lookupBarcode(barcode);
    if (mounted) {
      _barcodeFocus.requestFocus();
    }
  }

  void _setQuantity(CartLine line, int value) {
    if (value < 1) {
      return;
    }
    if (value > line.product.count) {
      showAppSnack(context, context.tr('posMaxStock'), error: true);
      return;
    }
    setState(() => line.count = value);
  }

  void _removeLine(CartLine line) {
    setState(() => _lines.remove(line));
  }

  Future<void> _clearCart() async {
    if (_lines.isEmpty) {
      return;
    }
    final confirmed = await confirmDialog(
      context,
      title: context.tr('posClearCart'),
      confirmLabel: context.tr('clear'),
      destructive: true,
    );
    if (!confirmed || !mounted) {
      return;
    }
    setState(() => _lines.clear());
  }

  Future<void> _completeSale() async {
    if (_lines.isEmpty || _busy) {
      return;
    }
    FocusScope.of(context).unfocus();
    setState(() => _busy = true);
    try {
      final data = await context.read<ApiClient>().post(
        '/pos/sales/create/',
        body: {
          'payment_type': _paymentType,
          'items': _lines
              .map(
                (line) => {
                  'barcode': line.product.barcode,
                  'count': line.count,
                },
              )
              .toList(),
        },
      );
      if (!mounted) {
        return;
      }
      final sale = PosSale.fromJson(asMap(data));
      setState(() {
        _lines.clear();
        _paymentType = 'cash';
      });
      HapticFeedback.mediumImpact();
      // POS yakunlanganda har bir mahsulot uchun alohida chekni chop etish
      // sahifasini avtomatik ochamiz (agar mavjud bo'lsa).
      await openPosReceiptForPrint(
        context,
        sale.allItemReceiptsUrl ?? sale.receiptUrl,
        autoPrint: true,
        silent: true,
      );
      await showSaleReceipt(context, sale);
    } on ApiException catch (error) {
      if (mounted) {
        showAppSnack(context, error.message, error: true);
      }
    } finally {
      if (mounted) {
        setState(() => _busy = false);
      }
    }
  }

  Future<void> _toggleTorch() async {
    try {
      await _scanner.toggleTorch();
      if (mounted) {
        setState(() => _torchOn = !_torchOn);
      }
    } catch (_) {
      if (mounted) {
        showAppSnack(context, context.tr('posScanError'), error: true);
      }
    }
  }

  Future<void> _openHistory() async {
    setState(() => _historyOpen = true);
    await Navigator.of(context).push(
      MaterialPageRoute(builder: (_) => const PosHistoryScreen()),
    );
    if (!mounted) {
      return;
    }
    setState(() => _historyOpen = false);
  }

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    final isStaff = auth.user?.isStaff ?? false;
    final keyboardOpen = MediaQuery.viewInsetsOf(context).bottom > 0;

    return Scaffold(
      backgroundColor: Colors.white,
      appBar: AppBar(
        title: Text(context.tr('posTitle'), style: AppText.display(size: 18)),
        actions: [
          IconButton(
            tooltip: context.tr('posHistory'),
            onPressed: _openHistory,
            icon: const Icon(Icons.history_rounded),
          ),
          if (isStaff && _lines.isNotEmpty)
            IconButton(
              tooltip: context.tr('posClearCart'),
              onPressed: _clearCart,
              icon: const Icon(Icons.delete_sweep_outlined),
            ),
        ],
      ),
      body: !isStaff
          ? EmptyState(
              icon: Icons.lock_outline_rounded,
              title: context.tr('posStaffOnly'),
            )
          : Column(
              children: [
                if (!keyboardOpen && !_historyOpen) _scannerPanel(context),
                _manualBarcodeField(context),
                Expanded(
                  child: _lines.isEmpty
                      ? EmptyState(
                          icon: Icons.qr_code_scanner_rounded,
                          title: context.tr('posCartEmpty'),
                        )
                      : _cartList(context),
                ),
                if (_lines.isNotEmpty) _checkoutBar(context),
              ],
            ),
    );
  }

  Widget _scannerPanel(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(16, 10, 16, 0),
      child: ClipRRect(
        borderRadius: BorderRadius.circular(16),
        child: SizedBox(
          height: 220,
          child: Stack(
            fit: StackFit.expand,
            children: [
              MobileScanner(
                controller: _scanner,
                onDetect: _onDetect,
                errorBuilder: (context, error) {
                  return Container(
                    color: AppColors.black,
                    alignment: Alignment.center,
                    padding: const EdgeInsets.all(20),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const Icon(
                          Icons.no_photography_outlined,
                          color: Colors.white70,
                          size: 34,
                        ),
                        const SizedBox(height: 10),
                        Text(
                          context.tr('posScanError'),
                          textAlign: TextAlign.center,
                          style: AppText.body(
                            size: 12,
                            color: Colors.white70,
                          ),
                        ),
                      ],
                    ),
                  );
                },
                placeholderBuilder: (context) => const ColoredBox(
                  color: AppColors.black,
                  child: Center(
                    child: CircularProgressIndicator(
                      strokeWidth: 2.4,
                      color: Colors.white,
                    ),
                  ),
                ),
              ),
              if (!_scannerPaused)
                IgnorePointer(
                  child: Center(
                    child: Container(
                      width: 250,
                      height: 140,
                      decoration: BoxDecoration(
                        borderRadius: BorderRadius.circular(14),
                        border: Border.all(
                          color: Colors.white.withValues(alpha: 0.9),
                          width: 2,
                        ),
                      ),
                    ),
                  ),
                ),
              Positioned(
                left: 10,
                right: 10,
                bottom: 8,
                child: Text(
                  _scannerPaused
                      ? context.tr('posScannerPaused')
                      : context.tr('posScanHint'),
                  textAlign: TextAlign.center,
                  maxLines: 2,
                  style: AppText.body(
                    size: 11,
                    color: Colors.white,
                  ),
                ),
              ),
              Positioned(
                top: 8,
                right: 8,
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    _scannerButton(
                      icon: _torchOn
                          ? Icons.flashlight_on_rounded
                          : Icons.flashlight_off_rounded,
                      onTap: _toggleTorch,
                    ),
                    const SizedBox(height: 8),
                    _scannerButton(
                      icon: _scannerPaused
                          ? Icons.play_arrow_rounded
                          : Icons.pause_rounded,
                      onTap: () =>
                          setState(() => _scannerPaused = !_scannerPaused),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _scannerButton({required IconData icon, required VoidCallback onTap}) {
    return Material(
      color: Colors.black.withValues(alpha: 0.55),
      shape: const CircleBorder(),
      child: InkWell(
        customBorder: const CircleBorder(),
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(8),
          child: Icon(icon, size: 19, color: Colors.white),
        ),
      ),
    );
  }

  Widget _manualBarcodeField(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(16, 10, 16, 6),
      child: Row(
        children: [
          Expanded(
            child: TextField(
              controller: _barcodeController,
              focusNode: _barcodeFocus,
              keyboardType: TextInputType.number,
              textInputAction: TextInputAction.done,
              inputFormatters: [
                FilteringTextInputFormatter.digitsOnly,
                LengthLimitingTextInputFormatter(13),
              ],
              onSubmitted: _submitManualBarcode,
              onTapOutside: (_) => _barcodeFocus.unfocus(),
              decoration: InputDecoration(
                isDense: true,
                hintText: context.tr('posBarcode'),
                prefixIcon: const Icon(Icons.qr_code_rounded, size: 20),
                suffixIcon: IconButton(
                  tooltip: context.tr('posAdd'),
                  onPressed: () =>
                      _submitManualBarcode(_barcodeController.text),
                  icon: const Icon(Icons.add_circle_outline_rounded),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _cartList(BuildContext context) {
    final currency = context.tr('currency');
    return ListView.separated(
      padding: const EdgeInsets.fromLTRB(16, 4, 16, 12),
      itemCount: _lines.length,
      separatorBuilder: (_, __) => const SizedBox(height: 8),
      itemBuilder: (context, index) {
        final line = _lines[index];
        final product = line.product;
        return Container(
          padding: const EdgeInsets.all(10),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(14),
            border: Border.all(color: AppColors.line),
          ),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              ClipRRect(
                borderRadius: BorderRadius.circular(10),
                child: AppImage(
                  path: product.image,
                  width: 56,
                  height: 56,
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      product.name,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: AppText.body(
                        size: 13,
                        weight: FontWeight.w600,
                      ),
                    ),
                    const SizedBox(height: 3),
                    Text(
                      '${formatPrice(product.finalPrice, currency)} · '
                      '${context.tr('posStockLeft')}: ${product.count}',
                      style: AppText.body(
                        size: 11,
                        color: AppColors.muted,
                      ),
                    ),
                    const SizedBox(height: 8),
                    Row(
                      children: [
                        QuantityStepper(
                          compact: true,
                          value: line.count,
                          max: product.count > 0 ? product.count : 1,
                          onChanged: (value) => _setQuantity(line, value),
                        ),
                        const Spacer(),
                        Text(
                          formatPrice(line.total, currency),
                          style: AppText.body(
                            size: 13,
                            weight: FontWeight.w700,
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
              SizedBox(
                width: 34,
                child: IconButton(
                  tooltip: context.tr('posDelete'),
                  padding: EdgeInsets.zero,
                  visualDensity: VisualDensity.compact,
                  onPressed: () => _removeLine(line),
                  icon: const Icon(
                    Icons.close_rounded,
                    size: 18,
                    color: AppColors.muted,
                  ),
                ),
              ),
            ],
          ),
        );
      },
    );
  }

  Widget _checkoutBar(BuildContext context) {
    final currency = context.tr('currency');
    return Container(
      decoration: const BoxDecoration(
        color: Colors.white,
        border: Border(top: BorderSide(color: AppColors.line)),
      ),
      child: SafeArea(
        top: false,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 10, 16, 10),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Row(
                children: [
                  Text(
                    '$_itemCount ${context.tr('itemCount')}',
                    style: AppText.body(size: 12, color: AppColors.muted),
                  ),
                  const Spacer(),
                  Text(
                    context.tr('total'),
                    style: AppText.body(size: 12, color: AppColors.muted),
                  ),
                  const SizedBox(width: 6),
                  Text(
                    formatPrice(_total, currency),
                    style: AppText.display(size: 18),
                  ),
                ],
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final entry in const [
                    ['cash', 'posCash'],
                    ['card', 'posCard'],
                    ['transfer', 'posTransfer'],
                  ])
                    ChoiceChip(
                      label: Text(context.tr(entry[1])),
                      selected: _paymentType == entry[0],
                      showCheckmark: false,
                      onSelected: (selected) {
                        if (selected) {
                          setState(() => _paymentType = entry[0]);
                        }
                      },
                    ),
                ],
              ),
              const SizedBox(height: 10),
              FilledButton.icon(
                onPressed: _busy ? null : _completeSale,
                icon: _busy
                    ? const SizedBox(
                        width: 17,
                        height: 17,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          color: Colors.white,
                        ),
                      )
                    : const Icon(Icons.point_of_sale_rounded, size: 19),
                label: Text(
                  _busy ? context.tr('posSelling') : context.tr('posSell'),
                ),
                style: FilledButton.styleFrom(
                  minimumSize: const Size.fromHeight(50),
                  disabledBackgroundColor: AppColors.line,
                  disabledForegroundColor: AppColors.muted,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// Sotuv chekini dialog ko'rinishida ko'rsatadi.
Future<void> showSaleReceipt(BuildContext context, PosSale sale) {
  final currency = context.tr('currency');
  return showDialog<void>(
    context: context,
    builder: (dialogContext) {
      return AlertDialog(
        backgroundColor: Colors.white,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(18),
        ),
        contentPadding: const EdgeInsets.fromLTRB(20, 20, 20, 4),
        title: Row(
          children: [
            const Icon(
              Icons.check_circle_rounded,
              color: AppColors.green,
              size: 24,
            ),
            const SizedBox(width: 8),
            Expanded(
              child: Text(
                context.tr('posSaleDone'),
                style: AppText.display(size: 17),
              ),
            ),
          ],
        ),
        content: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                '#${shortCode(sale.code).toUpperCase()}',
                textAlign: TextAlign.center,
                style: AppText.body(
                  size: 12,
                  weight: FontWeight.w700,
                  color: AppColors.muted,
                ),
              ),
              const SizedBox(height: 12),
              if (sale.sellerName.isNotEmpty)
                _receiptRow(context.tr('posSeller'), sale.sellerName),
              _receiptRow(context.tr('posPayment'), sale.paymentLabel),
              _receiptRow(context.tr('posDate'), formatDate(sale.createdAt)),
              const Padding(
                padding: EdgeInsets.symmetric(vertical: 8),
                child: Divider(),
              ),
              for (final item in sale.items)
                Padding(
                  padding: const EdgeInsets.only(bottom: 6),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Expanded(
                        child: Text(
                          '${item.name} × ${item.count}',
                          style: AppText.body(size: 12),
                        ),
                      ),
                      const SizedBox(width: 8),
                      Text(
                        formatPrice(item.total, currency),
                        style: AppText.body(size: 12),
                      ),
                    ],
                  ),
                ),
              const Padding(
                padding: EdgeInsets.symmetric(vertical: 6),
                child: Divider(),
              ),
              Row(
                children: [
                  Text(
                    context.tr('total'),
                    style: AppText.body(size: 13, weight: FontWeight.w600),
                  ),
                  const Spacer(),
                  Text(
                    formatPrice(sale.total, currency),
                    style: AppText.display(size: 17),
                  ),
                ],
              ),
              if (sale.receiptUrl != null ||
                  sale.allItemReceiptsUrl != null ||
                  sale.itemReceipts.isNotEmpty) ...[
                const SizedBox(height: 12),
                Text(
                  context.tr('posReceiptsIssued'),
                  style: AppText.body(
                    size: 11,
                    weight: FontWeight.w600,
                    color: AppColors.green,
                  ),
                ),
                const SizedBox(height: 8),
                if (sale.receiptUrl != null)
                  OutlinedButton.icon(
                    onPressed: () => openPosReceiptForPrint(
                      dialogContext,
                      sale.receiptUrl,
                    ),
                    icon: const Icon(Icons.print_outlined, size: 18),
                    label: Text(context.tr('posPrintReceipt')),
                  ),
                if (sale.allItemReceiptsUrl != null) ...[
                  const SizedBox(height: 8),
                  FilledButton.icon(
                    onPressed: () => openPosReceiptForPrint(
                      dialogContext,
                      sale.allItemReceiptsUrl,
                      autoPrint: true,
                    ),
                    icon: const Icon(Icons.receipt_long_rounded, size: 18),
                    label: Text(context.tr('posPrintAllItemReceipts')),
                  ),
                ],
                if (sale.itemReceipts.isNotEmpty) ...[
                  const SizedBox(height: 10),
                  Text(
                    context.tr('posItemReceipt'),
                    style: AppText.body(size: 11, color: AppColors.muted),
                  ),
                  const SizedBox(height: 4),
                  for (final receipt in sale.itemReceipts)
                    if (receipt.receiptUrl != null)
                      Padding(
                        padding: const EdgeInsets.only(bottom: 4),
                        child: InkWell(
                          borderRadius: BorderRadius.circular(8),
                          onTap: () => openPosReceiptForPrint(
                            dialogContext,
                            receipt.receiptUrl,
                          ),
                          child: Padding(
                            padding: const EdgeInsets.symmetric(
                              vertical: 6,
                              horizontal: 4,
                            ),
                            child: Row(
                              children: [
                                const Icon(
                                  Icons.print_outlined,
                                  size: 16,
                                  color: AppColors.muted,
                                ),
                                const SizedBox(width: 8),
                                Expanded(
                                  child: Text(
                                    '${receipt.itemIndex}/${receipt.totalItems} · ${receipt.name}',
                                    maxLines: 1,
                                    overflow: TextOverflow.ellipsis,
                                    style: AppText.body(size: 11),
                                  ),
                                ),
                                const Icon(
                                  Icons.open_in_new_rounded,
                                  size: 14,
                                  color: AppColors.muted,
                                ),
                              ],
                            ),
                          ),
                        ),
                      ),
                ],
              ],
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(),
            child: Text(context.tr('close')),
          ),
          FilledButton(
            onPressed: () => Navigator.of(dialogContext).pop(),
            style: FilledButton.styleFrom(
              minimumSize: const Size(0, 44),
              padding: const EdgeInsets.symmetric(horizontal: 18),
            ),
            child: Text(context.tr('posNewSale')),
          ),
        ],
      );
    },
  );
}

Future<void> openPosReceiptForPrint(
  BuildContext context,
  String? url, {
  bool autoPrint = false,
  bool silent = false,
}) async {
  if (url == null || url.isEmpty) {
    if (!silent && context.mounted) {
      showAppSnack(context, context.tr('posOpenPrintFailed'), error: true);
    }
    return;
  }
  final uri = Uri.tryParse(
    autoPrint && !url.contains('auto=')
        ? (url.contains('?') ? '$url&auto=1' : '$url?auto=1')
        : url,
  );
  if (uri == null) {
    if (!silent && context.mounted) {
      showAppSnack(context, context.tr('posOpenPrintFailed'), error: true);
    }
    return;
  }
  try {
    final opened = await launchUrl(uri, mode: LaunchMode.externalApplication);
    if (!opened && !silent && context.mounted) {
      showAppSnack(context, context.tr('posOpenPrintFailed'), error: true);
    }
  } catch (_) {
    if (!silent && context.mounted) {
      showAppSnack(context, context.tr('posOpenPrintFailed'), error: true);
    }
  }
}

Widget _receiptRow(String label, String value) {
  return Padding(
    padding: const EdgeInsets.only(bottom: 5),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Expanded(
          child: Text(
            label,
            style: AppText.body(size: 12, color: AppColors.muted),
          ),
        ),
        const SizedBox(width: 10),
        Flexible(
          child: Text(
            value,
            textAlign: TextAlign.right,
            style: AppText.body(size: 12, weight: FontWeight.w600),
          ),
        ),
      ],
    ),
  );
}
