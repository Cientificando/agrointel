import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../providers.dart';

/// Início: tarefas do dia e estado do caderno (AG-06 §3).
class HomeScreen extends ConsumerWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final seasons = ref.watch(seasonsProvider).value ?? const [];
    final pending = ref.watch(pendingCountProvider).value ?? 0;
    final active = seasons.where((s) => s.status == 'active' || s.status == 'planned').length;
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Card(
          child: ListTile(
            leading: const Icon(Icons.grass),
            title: Text('$active campanhas em curso'),
            subtitle: const Text('Abra o Campo para registar atividades e colheitas.'),
            onTap: () => context.go('/campo'),
          ),
        ),
        if (pending > 0)
          Card(
            child: ListTile(
              leading: const Icon(Icons.cloud_upload_outlined),
              title: Text('$pending registos guardados no telemóvel'),
              subtitle: const Text('Vão para o servidor quando houver rede.'),
              onTap: () => ref.read(syncEngineProvider).sync(),
            ),
          ),
        Card(
          child: ListTile(
            leading: const Icon(Icons.photo_camera_outlined),
            title: const Text('Planta com sintomas?'),
            subtitle: const Text('Tire uma fotografia para pedir um diagnóstico.'),
            onTap: () => context.go('/diagnostico'),
          ),
        ),
      ],
    );
  }
}
