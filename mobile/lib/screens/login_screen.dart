import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/ids.dart';
import '../providers.dart';
import '../theme.dart';

class LoginScreen extends ConsumerStatefulWidget {
  const LoginScreen({super.key});

  @override
  ConsumerState<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends ConsumerState<LoginScreen> {
  final _phone = TextEditingController();
  final _password = TextEditingController();
  String? _error;
  bool _busy = false;

  Future<void> _submit() async {
    final phone = normalizePhone(_phone.text);
    if (phone == null) {
      setState(() => _error = 'Número inválido. Use um telemóvel angolano: 9XX XXX XXX.');
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await ref.read(sessionProvider.notifier).login(phone, _password.text);
      await ref.read(syncEngineProvider).sync();
    } on DioException catch (e) {
      setState(
        () => _error = e.response?.statusCode == 401
            ? 'Telefone ou palavra-passe incorretos.'
            : 'Sem ligação ao servidor. Tente quando tiver rede.',
      );
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  void dispose() {
    _phone.dispose();
    _password.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('AgroIntel')),
      body: ListView(
        padding: const EdgeInsets.all(24),
        children: [
          Text(
            'Inteligência para quem cultiva.',
            style: Theme.of(context).textTheme.titleLarge?.copyWith(color: AiColors.terraNoite),
          ),
          const SizedBox(height: 24),
          TextField(
            controller: _phone,
            keyboardType: TextInputType.phone,
            decoration: const InputDecoration(labelText: 'Telefone', hintText: '923 456 789'),
          ),
          const SizedBox(height: 16),
          TextField(
            controller: _password,
            obscureText: true,
            decoration: const InputDecoration(labelText: 'Palavra-passe'),
          ),
          if (_error != null) ...[
            const SizedBox(height: 12),
            Text(
              _error!,
              style: const TextStyle(color: AiColors.alerta, fontWeight: FontWeight.w500),
            ),
          ],
          const SizedBox(height: 24),
          FilledButton(onPressed: _busy ? null : _submit, child: const Text('Entrar')),
        ],
      ),
    );
  }
}
