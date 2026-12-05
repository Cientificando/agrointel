import 'dart:async';
import 'dart:convert';

import 'package:dio/dio.dart';
import 'package:drift/drift.dart';

import '../data/api_client.dart';
import '../data/database.dart';

/// Estado sempre visível na barra superior (AG-06 §1 e §5).
enum SyncStatus {
  savedLocally('Guardado no telemóvel'),
  syncing('A sincronizar'),
  synced('Sincronizado'),
  error('Erro de sincronização');

  const SyncStatus(this.label);
  final String label;
}

const _cursorKey = 'sync_cursor';

/// Motor de sincronização offline-first (AG-02 §3, PRD-03.8, PRD-15).
class SyncEngine {
  SyncEngine(this.db, this.api);

  final AppDatabase db;
  final ApiClient api;
  final _controller = StreamController<SyncStatus>.broadcast();
  SyncStatus _status = SyncStatus.savedLocally;
  bool _running = false;

  SyncStatus get status => _status;
  Stream<SyncStatus> get statusStream => _controller.stream;

  void _set(SyncStatus value) {
    _status = value;
    _controller.add(value);
  }

  /// Envia a fila e recebe as alterações. Sem rede, os dados ficam guardados no telemóvel.
  Future<SyncStatus> sync() async {
    if (_running) return _status;
    _running = true;
    _set(SyncStatus.syncing);
    try {
      await _push();
      await _pull();
      final errors = await (db.select(db.outbox)..where((t) => t.state.equals('error'))).get();
      _set(errors.isEmpty ? SyncStatus.synced : SyncStatus.error);
    } on DioException {
      _set(SyncStatus.savedLocally);
    } finally {
      _running = false;
    }
    return _status;
  }

  Future<void> _push() async {
    while (true) {
      final ops =
          await (db.select(db.outbox)
                ..where((t) => t.state.equals('pending'))
                ..orderBy([(t) => OrderingTerm.asc(t.seq)])
                ..limit(200))
              .get();
      if (ops.isEmpty) return;
      final results = await api.push([
        for (final op in ops)
          {
            'op_id': op.opId,
            'entity': op.entity,
            'action': op.action,
            'id': op.recordId,
            'updated_at': op.updatedAt,
            'data': jsonDecode(op.payload),
          },
      ]);
      await db.transaction(() async {
        for (final result in results) {
          final opId = result['op_id'] as String;
          final state = result['status'] as String;
          if (state == 'error') {
            await (db.update(db.outbox)..where((t) => t.opId.equals(opId))).write(
              OutboxCompanion(state: const Value('error'), error: Value(result['detail'] as String?)),
            );
          } else {
            if (state == 'stale' && result['server'] is Map) {
              await applyChange((result['server'] as Map).cast<String, dynamic>()); // vence o servidor
            }
            await (db.delete(db.outbox)..where((t) => t.opId.equals(opId))).go();
          }
        }
      });
    }
  }

  Future<void> _pull() async {
    var cursor = await db.readValue(_cursorKey);
    while (true) {
      final page = await api.pull(cursor);
      final changes = (page['changes'] as List<dynamic>).cast<Map<String, dynamic>>();
      await db.transaction(() async {
        for (final change in changes) {
          await applyChange(change);
        }
        final next = page['next_cursor'] as String?;
        if (next != null && next.isNotEmpty) await db.writeValue(_cursorKey, next);
        cursor = next;
      });
      if (page['has_more'] != true) return;
    }
  }

  /// Aplica uma alteração do servidor ao espelho local (só as entidades que a app mostra).
  Future<void> applyChange(Map<String, dynamic> change) async {
    final data = (change['data'] as Map).cast<String, dynamic>();
    final id = change['id'] as String;
    final updatedAt = change['updated_at'] as String;
    final deleted = change['deleted'] == true;
    switch (change['entity']) {
      case 'farm':
        await db
            .into(db.farms)
            .insertOnConflictUpdate(
              FarmsCompanion.insert(
                id: id,
                name: data['name'] as String,
                provinceId: data['province'] as int,
                updatedAt: updatedAt,
                deleted: Value(deleted),
              ),
            );
      case 'plot':
        await db
            .into(db.plots)
            .insertOnConflictUpdate(
              PlotsCompanion.insert(
                id: id,
                farmId: data['farm'] as String,
                name: data['name'] as String,
                areaHa: '${data['area_ha']}',
                updatedAt: updatedAt,
                deleted: Value(deleted),
              ),
            );
      case 'season':
        await db
            .into(db.seasons)
            .insertOnConflictUpdate(
              SeasonsCompanion.insert(
                id: id,
                plotId: data['plot'] as String,
                cropId: data['crop'] as int,
                status: Value(data['status'] as String? ?? 'planned'),
                plantingDate: Value(data['planting_date'] as String?),
                updatedAt: updatedAt,
                deleted: Value(deleted),
              ),
            );
    }
  }

  Future<void> dispose() => _controller.close();
}
