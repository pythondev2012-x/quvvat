import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';

import '../l10n/l10n.dart';
import '../providers/auth_provider.dart';
import '../services/api_client.dart';
import '../theme/app_theme.dart';
import '../utils/ui.dart';
import '../widgets/app_logo.dart';
import 'login_screen.dart';

class RegisterScreen extends StatefulWidget {
  const RegisterScreen({super.key, this.mandatory = false});

  final bool mandatory;

  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  final _formKey = GlobalKey<FormState>();
  final _usernameController = TextEditingController();
  final _emailController = TextEditingController();
  final _phoneController = TextEditingController();
  final _codeController = TextEditingController();
  final _passwordController = TextEditingController();
  final _confirmController = TextEditingController();
  bool _obscure = true;
  bool _loading = false;
  bool _sendingCode = false;
  bool _verifyingCode = false;
  String? _phoneToken;
  String? _verificationToken;
  String? _telegramUrl;
  String? _debugCode;

  bool get _phoneVerified => _verificationToken != null;

  @override
  void dispose() {
    _usernameController.dispose();
    _emailController.dispose();
    _phoneController.dispose();
    _codeController.dispose();
    _passwordController.dispose();
    _confirmController.dispose();
    super.dispose();
  }

  void _resetVerification() {
    if (_phoneToken == null && _verificationToken == null) {
      return;
    }
    setState(() {
      _phoneToken = null;
      _verificationToken = null;
      _telegramUrl = null;
      _debugCode = null;
      _codeController.clear();
    });
  }

  Future<void> _sendCode() async {
    if (_sendingCode) {
      return;
    }
    final phone = _phoneController.text.trim();
    final digits = phone.replaceAll(RegExp(r'\D'), '');
    if (digits.length < 9) {
      showAppSnack(context, context.tr('phoneInvalid'), error: true);
      return;
    }

    setState(() {
      _sendingCode = true;
      _verificationToken = null;
    });
    try {
      final result =
          await context.read<AuthProvider>().requestPhoneCode(phone);
      if (!mounted) {
        return;
      }
      setState(() {
        _phoneToken = result['token'] as String?;
        _telegramUrl = result['telegram_url'] as String?;
        _debugCode = result['debug_code'] as String?;
      });
      showAppSnack(context, context.tr('codeSent'));
    } on ApiException catch (error) {
      if (mounted) {
        showAppSnack(context, error.message, error: true);
      }
    } catch (error) {
      if (mounted) {
        showAppSnack(context, error.toString(), error: true);
      }
    } finally {
      if (mounted) {
        setState(() => _sendingCode = false);
      }
    }
  }

  Future<void> _verifyCode() async {
    if (_verifyingCode || _phoneToken == null) {
      return;
    }
    final code = _codeController.text.trim();
    if (code.isEmpty) {
      showAppSnack(context, context.tr('codeRequired'), error: true);
      return;
    }

    setState(() => _verifyingCode = true);
    try {
      final token = await context.read<AuthProvider>().verifyPhone(
            token: _phoneToken!,
            code: code,
          );
      if (!mounted) {
        return;
      }
      setState(() => _verificationToken = token);
      showAppSnack(context, context.tr('phoneVerified'));
    } on ApiException catch (error) {
      if (mounted) {
        showAppSnack(context, error.message, error: true);
      }
    } catch (error) {
      if (mounted) {
        showAppSnack(context, error.toString(), error: true);
      }
    } finally {
      if (mounted) {
        setState(() => _verifyingCode = false);
      }
    }
  }

  Future<void> _openTelegram() async {
    final url = _telegramUrl;
    if (url == null || url.isEmpty) {
      return;
    }
    final opened = await launchUrl(
      Uri.parse(url),
      mode: LaunchMode.externalApplication,
    );
    if (!opened && mounted) {
      showAppSnack(context, context.tr('error'), error: true);
    }
  }

  Future<void> _submit() async {
    if (!(_formKey.currentState?.validate() ?? false) || _loading) {
      return;
    }
    if (_verificationToken == null) {
      showAppSnack(context, context.tr('phoneVerifyFirst'), error: true);
      return;
    }
    setState(() => _loading = true);
    try {
      await context.read<AuthProvider>().register(
        username: _usernameController.text,
        password: _passwordController.text,
        confirmPassword: _confirmController.text,
        email: _emailController.text,
        phone: _phoneController.text,
        verificationToken: _verificationToken!,
      );
      if (!mounted) {
        return;
      }
      Navigator.of(context).pop(true);
    } on ApiException catch (error) {
      if (mounted) {
        showAppSnack(context, error.message, error: true);
      }
    } catch (error) {
      if (mounted) {
        showAppSnack(context, error.toString(), error: true);
      }
    } finally {
      if (mounted) {
        setState(() => _loading = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.white,
      appBar: AppBar(
        leading: widget.mandatory
            ? null
            : IconButton(
                onPressed: () => Navigator.of(context).pop(),
                icon: const Icon(Icons.close_rounded),
              ),
      ),
      body: SafeArea(
        top: false,
        child: Form(
          key: _formKey,
          child: ListView(
            padding: const EdgeInsets.fromLTRB(24, 4, 24, 28),
            children: [
              const AppLogo(size: 38),
              const SizedBox(height: 34),
              Text(
                context.tr('createAccount'),
                style: AppText.display(size: 26),
              ),
              const SizedBox(height: 6),
              Text(
                context.tr('registerButton'),
                style: AppText.body(size: 14, color: AppColors.muted),
              ),
              const SizedBox(height: 28),
              TextFormField(
                controller: _usernameController,
                textInputAction: TextInputAction.next,
                autocorrect: false,
                decoration: InputDecoration(
                  labelText: context.tr('username'),
                  prefixIcon: const Icon(Icons.person_outline_rounded),
                ),
                validator: (value) => (value == null || value.trim().isEmpty)
                    ? context.tr('requiredField')
                    : null,
              ),
              const SizedBox(height: 12),
              TextFormField(
                controller: _emailController,
                keyboardType: TextInputType.emailAddress,
                textInputAction: TextInputAction.next,
                autocorrect: false,
                decoration: InputDecoration(
                  labelText: '${context.tr('email')} (${context.tr('optional')})',
                  prefixIcon: const Icon(Icons.mail_outline_rounded),
                ),
                validator: (value) {
                  final text = value?.trim() ?? '';
                  if (text.isEmpty) {
                    return null;
                  }
                  // Serverdagi tekshiruv bilan bir xil format.
                  final emailPattern = RegExp(
                    r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$',
                  );
                  if (!emailPattern.hasMatch(text)) {
                    return context.tr('emailInvalid');
                  }
                  return null;
                },
              ),
              const SizedBox(height: 12),
              TextFormField(
                controller: _phoneController,
                keyboardType: TextInputType.phone,
                textInputAction: TextInputAction.next,
                onChanged: (_) => _resetVerification(),
                decoration: InputDecoration(
                  labelText: '* ${context.tr('phone')}',
                  prefixIcon: const Icon(Icons.phone_outlined),
                  suffixIcon: _phoneVerified
                      ? const Icon(
                          Icons.verified_rounded,
                          color: AppColors.red,
                        )
                      : null,
                ),
                validator: (value) {
                  final digits =
                      (value ?? '').replaceAll(RegExp(r'\D'), '');
                  if (digits.length < 9) {
                    return context.tr('phoneInvalid');
                  }
                  return null;
                },
              ),
              const SizedBox(height: 12),
              _verificationBox(context),
              const SizedBox(height: 16),
              TextFormField(
                controller: _passwordController,
                obscureText: _obscure,
                textInputAction: TextInputAction.next,
                decoration: InputDecoration(
                  labelText: context.tr('password'),
                  prefixIcon: const Icon(Icons.lock_outline_rounded),
                  suffixIcon: IconButton(
                    onPressed: () => setState(() => _obscure = !_obscure),
                    icon: Icon(
                      _obscure
                          ? Icons.visibility_outlined
                          : Icons.visibility_off_outlined,
                    ),
                  ),
                ),
                validator: (value) {
                  if (value == null || value.isEmpty) {
                    return context.tr('requiredField');
                  }
                  if (value.length < 6) {
                    return context.tr('minPassword');
                  }
                  return null;
                },
              ),
              const SizedBox(height: 12),
              TextFormField(
                controller: _confirmController,
                obscureText: _obscure,
                textInputAction: TextInputAction.done,
                onFieldSubmitted: (_) => _submit(),
                decoration: InputDecoration(
                  labelText: context.tr('confirmPassword'),
                  prefixIcon: const Icon(Icons.lock_reset_rounded),
                ),
                validator: (value) {
                  if (value == null || value.isEmpty) {
                    return context.tr('requiredField');
                  }
                  if (value != _passwordController.text) {
                    return context.tr('passwordMismatch');
                  }
                  return null;
                },
              ),
              const SizedBox(height: 22),
              FilledButton(
                onPressed: _loading ? null : _submit,
                child: _loading
                    ? const SizedBox(
                        width: 20,
                        height: 20,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          color: Colors.white,
                        ),
                      )
                    : Text(context.tr('registerButton')),
              ),
              const SizedBox(height: 18),
              Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Text(
                    context.tr('haveAccount'),
                    style: AppText.body(size: 13, color: AppColors.muted),
                  ),
                  TextButton(
                    onPressed: () {
                      Navigator.of(context).pushReplacement(
                        MaterialPageRoute(
                          builder: (_) => LoginScreen(
                            mandatory: widget.mandatory,
                          ),
                        ),
                      );
                    },
                    child: Text(context.tr('login')),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _verificationBox(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: AppColors.ink.withValues(alpha: 0.03),
        borderRadius: BorderRadius.circular(14),
        border: Border.all(
          color: _phoneVerified ? AppColors.red : AppColors.line,
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(
                _phoneVerified
                    ? Icons.verified_user_rounded
                    : Icons.telegram_rounded,
                size: 18,
                color: AppColors.red,
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  context.tr('verifyPhone'),
                  style: AppText.body(size: 13, weight: FontWeight.w600),
                ),
              ),
            ],
          ),
          const SizedBox(height: 6),
          Text(
            _phoneVerified
                ? context.tr('phoneVerified')
                : context.tr('verifyPhoneHint'),
            style: AppText.body(size: 12, color: AppColors.muted),
          ),
          if (!_phoneVerified) ...[
            const SizedBox(height: 10),
            if (_phoneToken == null)
              OutlinedButton.icon(
                onPressed: _sendingCode ? null : _sendCode,
                icon: _sendingCode
                    ? const SizedBox(
                        width: 15,
                        height: 15,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.send_rounded, size: 16),
                label: Text(context.tr('sendCode')),
              )
            else ...[
              if (_telegramUrl != null && _telegramUrl!.isNotEmpty) ...[
                OutlinedButton.icon(
                  onPressed: _openTelegram,
                  icon: const Icon(Icons.open_in_new_rounded, size: 16),
                  label: Text(context.tr('openTelegram')),
                ),
                const SizedBox(height: 8),
              ],
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(
                    child: TextFormField(
                      controller: _codeController,
                      keyboardType: TextInputType.number,
                      decoration: InputDecoration(
                        labelText: context.tr('verificationCode'),
                        prefixIcon: const Icon(Icons.pin_outlined),
                        isDense: true,
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Padding(
                    padding: const EdgeInsets.only(top: 3),
                    child: FilledButton(
                      onPressed: _verifyingCode ? null : _verifyCode,
                      child: _verifyingCode
                          ? const SizedBox(
                              width: 18,
                              height: 18,
                              child: CircularProgressIndicator(
                                strokeWidth: 2,
                                color: Colors.white,
                              ),
                            )
                          : Text(context.tr('verifyCode')),
                    ),
                  ),
                ],
              ),
              if (_debugCode != null) ...[
                const SizedBox(height: 8),
                Text(
                  '${context.tr('debugCode')}: $_debugCode',
                  style: AppText.body(size: 12, color: AppColors.red),
                ),
              ],
              const SizedBox(height: 6),
              TextButton(
                onPressed: _sendingCode ? null : _sendCode,
                child: Text(context.tr('sendCodeAgain')),
              ),
            ],
          ],
        ],
      ),
    );
  }
}
