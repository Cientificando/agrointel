import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../providers.dart';
import '../sync/sync_engine.dart';
import '../theme.dart';

/// Indicador de sincronização, sempre visível (AG-06 §1.5 e §5). Tocar sincroniza agora.
class SyncIndicator extends ConsumerWidget {
  const SyncIndicator({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final status = ref.watch(syncStatusProvider).value ?? SyncStatus.savedLocally;
    final pending = ref.watch(pendingCountProvider).value ?? 0;
    final shown = status == SyncStatus.synced && pending > 0 ? SyncStatus.savedLocally : status;
    final color = switch (shown) {
      SyncStatus.synced => AiColors.brotoClaro,
      SyncStatus.syncing => Colors.white,
      SyncStatus.savedLocally => AiColors.colheita,
      SyncStatus.error => AiColors.alerta,
    };
    return Semantics(
      liveRegion: true,
      label: shown.label,
      child: TextButton.icon(
        onPressed: () => ref.read(syncEngineProvider).sync(),
        style: TextButton.styleFrom(foregroundColor: Colors.white, minimumSize: const Size(48, 48)),
        icon: Icon(Icons.circle, size: 10, color: color),
        label: Text(shown.label, style: const TextStyle(fontSize: 13)),
      ),
    );
  }
}
