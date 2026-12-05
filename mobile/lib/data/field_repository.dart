import 'dart:convert';

import 'package:drift/drift.dart';

import '../core/ids.dart';
import 'database.dart';

/// Escritas do caderno de campo: vão para a base local **e** para a fila (AG-02 §3).
class FieldRepository {
  FieldRepository(this.db, {DateTime Function()? clock}) : _clock = clock ?? DateTime.now;

  final AppDatabase db;
  final DateTime Function() _clock;

  String _now() => _clock().toUtc().toIso8601String();

  Future<void> _enqueue(
    String entity,
    String id,
    Map<String, dynamic> data,
    String updatedAt, {
    String action = 'upsert',
  }) {
    return db
        .into(db.outbox)
        .insert(
          OutboxCompanion.insert(
            opId: uuidV4(),
            entity: entity,
            action: action,
            recordId: id,
            updatedAt: updatedAt,
            payload: jsonEncode(data),
          ),
        );
  }

  Future<String> createFarm({required String name, required int provinceId}) async {
    final id = uuidV4();
    final now = _now();
    await db.transaction(() async {
      await db.into(db.farms).insert(FarmsCompanion.insert(id: id, name: name, provinceId: provinceId, updatedAt: now));
      await _enqueue('farm', id, {'name': name, 'province': provinceId, 'source': 'app'}, now);
    });
    return id;
  }

  Future<String> createPlot({required String farmId, required String name, required String areaHa}) async {
    final id = uuidV4();
    final now = _now();
    await db.transaction(() async {
      await db
          .into(db.plots)
          .insert(PlotsCompanion.insert(id: id, farmId: farmId, name: name, areaHa: areaHa, updatedAt: now));
      await _enqueue('plot', id, {'farm': farmId, 'name': name, 'area_ha': areaHa}, now);
    });
    return id;
  }

  Future<String> createSeason({required String plotId, required int cropId, String? plantingDate}) async {
    final id = uuidV4();
    final now = _now();
    await db.transaction(() async {
      await db
          .into(db.seasons)
          .insert(
            SeasonsCompanion.insert(
              id: id,
              plotId: plotId,
              cropId: cropId,
              plantingDate: Value(plantingDate),
              updatedAt: now,
            ),
          );
      await _enqueue('season', id, {
        'plot': plotId,
        'crop': cropId,
        'planting_date': plantingDate,
        'source': 'app',
      }, now);
    });
    return id;
  }

  Stream<List<Farm>> watchFarms() =>
      (db.select(db.farms)
            ..where((t) => t.deleted.equals(false))
            ..orderBy([(t) => OrderingTerm.asc(t.name)]))
          .watch();

  Stream<List<Season>> watchSeasons() => (db.select(db.seasons)..where((t) => t.deleted.equals(false))).watch();
}
