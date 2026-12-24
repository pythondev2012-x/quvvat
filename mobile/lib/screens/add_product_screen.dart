import 'dart:math';

import 'package:barcode/barcode.dart' as barcode_lib;
import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:image_picker/image_picker.dart';
import 'package:mobile_scanner/mobile_scanner.dart';
import 'package:provider/provider.dart';

import '../l10n/l10n.dart';
import '../models/category.dart';
import '../models/product.dart';
import '../services/api_client.dart';
import '../utils/ui.dart';

const List<BarcodeFormat> _scannerFormats = [
  BarcodeFormat.ean13,
  BarcodeFormat.ean8,
  BarcodeFormat.upcA,
  BarcodeFormat.upcE,
  BarcodeFormat.code128,
  BarcodeFormat.code39,
  BarcodeFormat.code93,
  BarcodeFormat.itf14,
  BarcodeFormat.qrCode,
];

/// Ichki EAN-13: `200` prefiksi + 9 tasodifiy raqam + nazorat raqami.
/// Backenddagi `main/barcode.py` bilan bir xil formatda.
String generateEan13() {
  final random = Random.secure();
  final body = '200${List<int>.generate(9, (_) => random.nextInt(10)).join()}';
  var sum = 0;
  for (var i = 0; i < 12; i++) {
    sum += (i.isEven ? 1 : 3) * int.parse(body[i]);
  }
  return '$body${(10 - sum % 10) % 10}';
}

String? _firstBarcodeValue(BarcodeCapture? capture) {
  if (capture == null) return null;
  for (final item in capture.barcodes) {
    final value = item.rawValue?.trim();
    if (value != null && value.isNotEmpty) return value;
  }
  return null;
}

class AddProductScreen extends StatefulWidget {
  const AddProductScreen({super.key, this.product});

  final Product? product;

  @override
  State<AddProductScreen> createState() => _AddProductScreenState();
}

class _AddProductScreenState extends State<AddProductScreen> {
  final _formKey = GlobalKey<FormState>();
  final _nameController = TextEditingController();
  final _barcodeController = TextEditingController();
  final _priceController = TextEditingController();
  final _countController = TextEditingController();
  final _brandController = TextEditingController();
  final _sizeController = TextEditingController();
  final _colorController = TextEditingController();
  final _materialController = TextEditingController();
  final _warrantyController = TextEditingController();
  final _countryController = TextEditingController();
  final _descriptionController = TextEditingController();

  final List<Category> _categories = [];
  Category? _selectedCategory;
  bool _loading = false;
  bool _scanningPhoto = false;

  @override
  void initState() {
    super.initState();
    final product = widget.product;
    if (product != null) {
      _nameController.text = product.name;
      _barcodeController.text = product.barcode;
      _priceController.text = product.price.toString();
      _countController.text = product.count.toString();
      _brandController.text = product.brand;
      _sizeController.text = product.size;
      _colorController.text = product.color;
      _materialController.text = product.material;
      _warrantyController.text = product.warranty;
      _countryController.text = product.country;
      _descriptionController.text = product.description;
      _selectedCategory = product.category;
    } else {
      _barcodeController.text = generateEan13();
    }
    _barcodeController.addListener(() => setState(() {}));
    _loadCategories();
  }

  Future<void> _loadCategories() async {
    try {
      final data = await context.read<ApiClient>().get('/categories/');
      final raw = data is Map ? data['results'] : data;
      final list = Category.listFrom(raw);
      if (!mounted || list.isEmpty) return;
      setState(() {
        _categories
          ..clear()
          ..addAll(list);
        _selectedCategory ??= list.first;
      });
    } catch (_) {
      // Kategoriyalar yuklanmasa, eski tanlov saqlanadi.
    }
  }

  @override
  void dispose() {
    _nameController.dispose();
    _barcodeController.dispose();
    _priceController.dispose();
    _countController.dispose();
    _brandController.dispose();
    _sizeController.dispose();
    _colorController.dispose();
    _materialController.dispose();
    _warrantyController.dispose();
    _countryController.dispose();
    _descriptionController.dispose();
    super.dispose();
  }

  void _setBarcode(String value) {
    final clean = value.trim().replaceAll(RegExp(r'\s+'), '');
    if (clean.isEmpty) return;
    if (clean.length > 13) {
      showAppSnack(
        context,
        'Shtrix-kod 13 belgidan oshmasligi kerak.',
        error: true,
      );
      return;
    }
    _barcodeController.text = clean;
    showAppSnack(context, 'Shtrix-kod olindi: $clean');
  }

  Future<void> _scanFromImage(ImageSource source) async {
    if (_scanningPhoto) return;
    setState(() => _scanningPhoto = true);
    MobileScannerController? controller;
    try {
      final picker = ImagePicker();
      final file = await picker.pickImage(
        source: source,
        imageQuality: 92,
      );
      if (file == null || !mounted) return;
      controller = MobileScannerController();
      final capture = await controller.analyzeImage(
        file.path,
        formats: _scannerFormats,
      );
      final value = _firstBarcodeValue(capture);
      if (!mounted) return;
      if (value == null) {
        showAppSnack(context, 'Rasmda shtrix-kod topilmadi.', error: true);
        return;
      }
      _setBarcode(value);
    } catch (e) {
      if (mounted) {
        showAppSnack(context, 'Rasmni o\'qib bo\'lmadi: $e', error: true);
      }
    } finally {
      await controller?.dispose();
      if (mounted) setState(() => _scanningPhoto = false);
    }
  }

  Future<void> _openCameraSheet() async {
    final choice = await showModalBottomSheet<String>(
      context: context,
      builder: (context) => SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            ListTile(
              leading: const Icon(Icons.qr_code_scanner),
              title: const Text('Kamera bilan skanerlash'),
              subtitle: const Text('Shtrix-kodni kamera oldiga tuting'),
              onTap: () => Navigator.pop(context, 'live'),
            ),
            ListTile(
              leading: const Icon(Icons.photo_camera),
              title: const Text('Rasmga olib o\'qish'),
              subtitle: const Text('Kamera bilan rasm olib, shtrix-kodni aniqlash'),
              onTap: () => Navigator.pop(context, 'camera'),
            ),
            ListTile(
              leading: const Icon(Icons.photo_library_outlined),
              title: const Text('Galereyadan rasm tanlash'),
              subtitle: const Text('Mavjud rasmdagi shtrix-kodni o\'qish'),
              onTap: () => Navigator.pop(context, 'gallery'),
            ),
          ],
        ),
      ),
    );
    if (choice == null || !mounted) return;
    if (choice == 'live') {
      final value = await Navigator.push<String>(
        context,
        MaterialPageRoute<String>(
          builder: (_) => const _BarcodeCameraSheet(),
          fullscreenDialog: true,
        ),
      );
      if (value != null && mounted) _setBarcode(value);
    } else if (choice == 'camera') {
      await _scanFromImage(ImageSource.camera);
    } else if (choice == 'gallery') {
      await _scanFromImage(ImageSource.gallery);
    }
  }

  Widget _buildBarcodePreview(String value) {
    if (value.isEmpty) return const SizedBox.shrink();
    try {
      final svg = barcode_lib.Barcode.code128().toSvg(
        value,
        width: 220,
        height: 56,
      );
      return Container(
        color: Colors.white,
        padding: const EdgeInsets.symmetric(vertical: 6),
        child: SvgPicture.string(svg, width: 220, height: 56),
      );
    } catch (_) {
      return Text(value, style: const TextStyle(fontWeight: FontWeight.bold));
    }
  }

  Future<void> _save() async {
    if (!_formKey.currentState!.validate()) return;
    if (_selectedCategory == null) {
      showAppSnack(context, 'Kategoriyani tanlang.', error: true);
      return;
    }
    setState(() => _loading = true);
    try {
      // `code` backendda avtomatik (uuid4) yaratiladi; POS skaneri
      // aynan `barcode` maydoni bo'yicha mahsulotni topadi.
      final body = {
        'name': _nameController.text.trim(),
        'barcode': _barcodeController.text.trim(),
        'price': double.parse(_priceController.text.trim()),
        'count': int.parse(_countController.text.trim()),
        'brand': _brandController.text.trim(),
        'size': _sizeController.text.trim(),
        'color': _colorController.text.trim(),
        'material': _materialController.text.trim(),
        'warranty': _warrantyController.text.trim(),
        'country': _countryController.text.trim(),
        'description': _descriptionController.text.trim(),
        'category': _selectedCategory!.id,
      };

      if (widget.product != null) {
        await context.read<ApiClient>().patch(
          '/admin/products/${widget.product!.id}/',
          body: body,
        );
      } else {
        await context.read<ApiClient>().post('/admin/products/', body: body);
      }

      if (mounted) {
        showAppSnack(
          context,
          widget.product != null ? 'Mahsulot yangilandi' : 'Mahsulot qo\'shildi',
        );
        Navigator.pop(context, true);
      }
    } catch (e) {
      if (mounted) {
        showAppSnack(context, 'Xatolik: $e', error: true);
      }
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final barcode = _barcodeController.text.trim();
    return Scaffold(
      backgroundColor: Colors.white,
      appBar: AppBar(
        title: Text(
          widget.product != null
              ? 'Mahsulotni tahrirlash'
              : context.tr('addNewProduct'),
        ),
      ),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            TextFormField(
              controller: _nameController,
              decoration: const InputDecoration(labelText: 'Mahsulot nomi'),
              validator: (v) =>
                  v?.trim().isEmpty ?? true ? 'Kiritish shart' : null,
            ),
            const SizedBox(height: 12),
            if (_categories.isNotEmpty)
              DropdownButtonFormField<Category>(
                initialValue: _selectedCategory,
                decoration: const InputDecoration(labelText: 'Kategoriya'),
                items: [
                  for (final category in _categories)
                    DropdownMenuItem<Category>(
                      value: category,
                      child: Text(category.displayName),
                    ),
                ],
                onChanged: (value) =>
                    setState(() => _selectedCategory = value),
                validator: (value) => value == null ? 'Tanlang' : null,
              ),
            const SizedBox(height: 12),
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: Colors.grey[100],
                borderRadius: BorderRadius.circular(8),
                border: Border.all(color: Colors.grey[300]!),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      const Expanded(
                        child: Text(
                          'Shtrix-kod (POS skaneri uchun)',
                          style: TextStyle(fontSize: 12, color: Colors.grey),
                        ),
                      ),
                      if (widget.product == null)
                        IconButton(
                          tooltip: 'Yangi avtomatik shtrix-kod',
                          icon: const Icon(Icons.refresh, size: 20),
                          onPressed: () =>
                              _setBarcode(generateEan13()),
                        ),
                      IconButton(
                        tooltip: 'Kamera / rasmdan o\'qish',
                        icon: _scanningPhoto
                            ? const SizedBox(
                                width: 18,
                                height: 18,
                                child: CircularProgressIndicator(strokeWidth: 2),
                              )
                            : const Icon(Icons.qr_code_scanner),
                        onPressed: _scanningPhoto ? null : _openCameraSheet,
                      ),
                    ],
                  ),
                  TextFormField(
                    controller: _barcodeController,
                    decoration: const InputDecoration(
                      labelText: 'Shtrix-kod (qo\'lda yoki kamera orqali)',
                      border: OutlineInputBorder(),
                      isDense: true,
                    ),
                    keyboardType: TextInputType.text,
                    maxLength: 13,
                    validator: (v) {
                      final text = v?.trim() ?? '';
                      if (text.isEmpty) return 'Shtrix-kod kiritish shart';
                      if (text.length > 13) return '13 belgidan oshmasin';
                      return null;
                    },
                  ),
                  const SizedBox(height: 8),
                  Center(child: _buildBarcodePreview(barcode)),
                ],
              ),
            ),
            const SizedBox(height: 12),
            TextFormField(
              controller: _priceController,
              decoration: const InputDecoration(labelText: 'Narx'),
              keyboardType: TextInputType.number,
              validator: (v) =>
                  v?.trim().isEmpty ?? true ? 'Kiritish shart' : null,
            ),
            const SizedBox(height: 12),
            TextFormField(
              controller: _countController,
              decoration: const InputDecoration(labelText: 'Soni'),
              keyboardType: TextInputType.number,
              validator: (v) =>
                  v?.trim().isEmpty ?? true ? 'Kiritish shart' : null,
            ),
            const SizedBox(height: 12),
            TextFormField(
              controller: _brandController,
              decoration: const InputDecoration(labelText: 'Brend'),
            ),
            const SizedBox(height: 12),
            TextFormField(
              controller: _sizeController,
              decoration: const InputDecoration(labelText: 'O\'lcham'),
            ),
            const SizedBox(height: 12),
            TextFormField(
              controller: _colorController,
              decoration: const InputDecoration(labelText: 'Rang'),
            ),
            const SizedBox(height: 12),
            TextFormField(
              controller: _materialController,
              decoration: const InputDecoration(labelText: 'Material'),
            ),
            const SizedBox(height: 12),
            TextFormField(
              controller: _warrantyController,
              decoration: const InputDecoration(labelText: 'Kafolat'),
            ),
            const SizedBox(height: 12),
            TextFormField(
              controller: _countryController,
              decoration: const InputDecoration(labelText: 'Davlat'),
            ),
            const SizedBox(height: 12),
            TextFormField(
              controller: _descriptionController,
              decoration: const InputDecoration(labelText: 'Tavsif'),
              maxLines: 3,
            ),
            const SizedBox(height: 24),
            FilledButton(
              onPressed: _loading ? null : _save,
              child: _loading
                  ? const SizedBox(
                      width: 18,
                      height: 18,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : Text(context.tr('save')),
            ),
          ],
        ),
      ),
    );
  }
}

/// Jonli kamera orqali shtrix-kod skanerlash oynasi.
class _BarcodeCameraSheet extends StatefulWidget {
  const _BarcodeCameraSheet();

  @override
  State<_BarcodeCameraSheet> createState() => _BarcodeCameraSheetState();
}

class _BarcodeCameraSheetState extends State<_BarcodeCameraSheet> {
  final MobileScannerController _controller = MobileScannerController(
    formats: _scannerFormats,
    detectionSpeed: DetectionSpeed.noDuplicates,
  );
  bool _handled = false;

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  void _onDetect(BarcodeCapture capture) {
    if (_handled) return;
    final value = _firstBarcodeValue(capture);
    if (value == null) return;
    _handled = true;
    if (mounted) Navigator.pop(context, value);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Shtrix-kodni skanerlash'),
        actions: [
          IconButton(
            tooltip: 'Chiroq',
            icon: const Icon(Icons.flashlight_on_outlined),
            onPressed: () => _controller.toggleTorch(),
          ),
        ],
      ),
      body: Stack(
        children: [
          MobileScanner(controller: _controller, onDetect: _onDetect),
          Center(
            child: Container(
              width: 260,
              height: 130,
              decoration: BoxDecoration(
                border: Border.all(color: Colors.red, width: 3),
                borderRadius: BorderRadius.circular(12),
              ),
            ),
          ),
          const Positioned(
            left: 0,
            right: 0,
            bottom: 32,
            child: Center(
              child: DecoratedBox(
                decoration: BoxDecoration(
                  color: Colors.black54,
                  borderRadius: BorderRadius.all(Radius.circular(8)),
                ),
                child: Padding(
                  padding: EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                  child: Text(
                    'Shtrix-kodni ramkaga tuting',
                    style: TextStyle(color: Colors.white),
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
