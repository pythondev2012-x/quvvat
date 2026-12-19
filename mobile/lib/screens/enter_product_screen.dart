import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../l10n/l10n.dart';
import '../services/api_client.dart';
import '../utils/ui.dart';

class EnterProductScreen extends StatefulWidget {
  const EnterProductScreen({super.key});

  @override
  State<EnterProductScreen> createState() => _EnterProductScreenState();
}

class _EnterProductScreenState extends State<EnterProductScreen> {
  final _formKey = GlobalKey<FormState>();
  final _codeController = TextEditingController();
  final _quantityController = TextEditingController();
  bool _loading = false;

  @override
  void dispose() {
    _codeController.dispose();
    _quantityController.dispose();
    super.dispose();
  }

  Future<void> _enterProduct() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() => _loading = true);
    try {
      await context.read<ApiClient>().post('/admin/products/enter/', body: {
        'code': _codeController.text.trim(),
        'quantity': int.parse(_quantityController.text),
      });
      if (mounted) {
        showAppSnack(context, 'Mahsulot kiritildi');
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
        title: Text(context.tr('enterProduct')),
      ),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            TextFormField(
              controller: _codeController,
              decoration: const InputDecoration(labelText: 'Mahsulot kodi'),
              validator: (v) => v?.isEmpty ?? true ? 'Kiritish shart' : null,
            ),
            const SizedBox(height: 16),
            TextFormField(
              controller: _quantityController,
              decoration: const InputDecoration(labelText: 'Soni'),
              keyboardType: TextInputType.number,
              validator: (v) => v?.isEmpty ?? true ? 'Kiritish shart' : null,
            ),
            const SizedBox(height: 24),
            FilledButton(
              onPressed: _loading ? null : _enterProduct,
              child: _loading ? const CircularProgressIndicator() : Text(context.tr('save')),
            ),
          ],
        ),
      ),
    );
  }
}
