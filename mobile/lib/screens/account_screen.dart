import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../providers.dart';

class AccountScreen extends ConsumerWidget {
  const AccountScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final pending = ref.watch(pendingCountProvider).value ?? 0;
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Card(
          child: ListTile(
            leading: const Icon(Icons.sync),
            title: const Text('Sincronizar agora'),
            subtitle: Text(pending == 0 ? 'Tudo enviado.' : '$pending registos à espera de rede.'),
            onTap: () => ref.read(syncEngineProvider).sync(),
          ),
        ),
        Card(
          child: ListTile(
            leading: const Icon(Icons.logout),
            title: const Text('Sair'),
            onTap: () => ref.read(sessionProvider.notifier).logout(),
          ),
        ),
      ],
    );
  }
}
