import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../l10n/l10n.dart';
import '../models/category.dart';
import '../models/product.dart';
import '../services/api_client.dart';
import '../utils/ui.dart';

class AddProductScreen extends StatefulWidget {
  const AddProductScreen({super.key, this.product});

  final Product? product;

  @override
  State<AddProductScreen> createState() => _AddProductScreenState();
}

class _AddProductScreenState extends State<AddProductScreen> {
  final _formKey = GlobalKey<FormState>();
  final _nameController = TextEditingController();
  final _codeController = TextEditingController();
  final _priceController = TextEditingController();
  final _countController = TextEditingController();
  final _brandController = TextEditingController();
  final _sizeController = TextEditingController();
  final _colorController = TextEditingController();
  final _materialController = TextEditingController();
  final _warrantyController = TextEditingController();
  final _countryController = TextEditingController();
  final _descriptionController = TextEditingController();

  Category? _selectedCategory;
  bool _loading = false;

  @override
  void initState() {
    super.initState();
    if (widget.product != null) {
      _nameController.text = widget.product!.name;
      _codeController.text = widget.product!.code;
      _priceController.text = widget.product!.price.toString();
      _countController.text = widget.product!.count.toString();
      _brandController.text = widget.product!.brand;
      _sizeController.text = widget.product!.size;
      _colorController.text = widget.product!.color;
      _materialController.text = widget.product!.material;
      _warrantyController.text = widget.product!.warranty;
      _countryController.text = widget.product!.country;
      _descriptionController.text = widget.product!.description;
      _selectedCategory = widget.product!.category;
    }
  }

  @override
  void dispose() {
    _nameController.dispose();
    _codeController.dispose();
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

  Future<void> _save() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() => _loading = true);
    try {
      final body = {
        'name': _nameController.text.trim(),
        'code': _codeController.text.trim(),
        'price': double.parse(_priceController.text),
        'count': int.parse(_countController.text),
        'brand': _brandController.text.trim(),
        'size': _sizeController.text.trim(),
        'color': _colorController.text.trim(),
        'material': _materialController.text.trim(),
        'warranty': _warrantyController.text.trim(),
        'country': _countryController.text.trim(),
        'description': _descriptionController.text.trim(),
        if (_selectedCategory != null) 'category': _selectedCategory!.id,
      };

      if (widget.product != null) {
        await context.read<ApiClient>().patch('/admin/products/${widget.product!.id}/', body: body);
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
        showAppSnack(context, 'Xatolik: $e');
      }
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.white,
      appBar: AppBar(
        title: Text(widget.product != null ? 'Mahsulotni tahrirlash' : context.tr('addNewProduct')),
      ),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            TextFormField(
              controller: _nameController,
              decoration: const InputDecoration(labelText: 'Mahsulot nomi'),
              validator: (v) => v?.isEmpty ?? true ? 'Kiritish shart' : null,
            ),
            TextFormField(
              controller: _codeController,
              decoration: const InputDecoration(labelText: 'Kod'),
              validator: (v) => v?.isEmpty ?? true ? 'Kiritish shart' : null,
            ),
            TextFormField(
              controller: _priceController,
              decoration: const InputDecoration(labelText: 'Narx'),
              keyboardType: TextInputType.number,
              validator: (v) => v?.isEmpty ?? true ? 'Kiritish shart' : null,
            ),
            TextFormField(
              controller: _countController,
              decoration: const InputDecoration(labelText: 'Soni'),
              keyboardType: TextInputType.number,
              validator: (v) => v?.isEmpty ?? true ? 'Kiritish shart' : null,
            ),
            TextFormField(
              controller: _brandController,
              decoration: const InputDecoration(labelText: 'Brend'),
            ),
            TextFormField(
              controller: _sizeController,
              decoration: const InputDecoration(labelText: 'O\'lcham'),
            ),
            TextFormField(
              controller: _colorController,
              decoration: const InputDecoration(labelText: 'Rang'),
            ),
            TextFormField(
              controller: _materialController,
              decoration: const InputDecoration(labelText: 'Material'),
            ),
            TextFormField(
              controller: _warrantyController,
              decoration: const InputDecoration(labelText: 'Kafolat'),
            ),
            TextFormField(
              controller: _countryController,
              decoration: const InputDecoration(labelText: 'Davlat'),
            ),
            TextFormField(
              controller: _descriptionController,
              decoration: const InputDecoration(labelText: 'Tavsif'),
              maxLines: 3,
            ),
            const SizedBox(height: 20),
            FilledButton(
              onPressed: _loading ? null : _save,
              child: _loading ? const CircularProgressIndicator() : Text(context.tr('save')),
            ),
          ],
        ),
      ),
    );
  }
}
