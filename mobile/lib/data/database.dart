import 'package:drift/drift.dart';
import 'package:drift_flutter/drift_flutter.dart';

part 'database.g.dart';

/// Espelho local do caderno de campo (AG-02 §3). As datas de sincronização são ISO-8601 em UTC.
class Farms extends Table {
  TextColumn get id => text()();
  TextColumn get name => text()();
  IntColumn get provinceId => integer()();
  TextColumn get updatedAt => text()();
  BoolColumn get deleted => boolean().withDefault(const Constant(false))();

  @override
  Set<Column> get primaryKey => {id};
}

class Plots extends Table {
  TextColumn get id => text()();
  TextColumn get farmId => text()();
  TextColumn get name => text()();
  TextColumn get areaHa => text()();
  TextColumn get updatedAt => text()();
  BoolColumn get deleted => boolean().withDefault(const Constant(false))();

  @override
  Set<Column> get primaryKey => {id};
}

class Seasons extends Table {
  TextColumn get id => text()();
  TextColumn get plotId => text()();
  IntColumn get cropId => integer()();
  TextColumn get status => text().withDefault(const Constant('planned'))();
  TextColumn get plantingDate => text().nullable()();
  TextColumn get updatedAt => text()();
  BoolColumn get deleted => boolean().withDefault(const Constant(false))();

  @override
  Set<Column> get primaryKey => {id};
}

/// Fila de operações à espera de rede (AG-02 §3, passo 2).
class Outbox extends Table {
  TextColumn get opId => text()();
  TextColumn get entity => text()();
  TextColumn get action => text()();
  TextColumn get recordId => text()();
  TextColumn get updatedAt => text()();
  TextColumn get payload => text()();
  TextColumn get state => text().withDefault(const Constant('pending'))();
  TextColumn get error => text().nullable()();
  IntColumn get seq => integer().autoIncrement()();
}

class KeyValues extends Table {
  TextColumn get key => text()();
  TextColumn get value => text()();

  @override
  Set<Column> get primaryKey => {key};
}

@DriftDatabase(tables: [Farms, Plots, Seasons, Outbox, KeyValues])
class AppDatabase extends _$AppDatabase {
  AppDatabase(super.executor);

  /// Base no armazenamento da app (produção).
  factory AppDatabase.onDevice() => AppDatabase(driftDatabase(name: 'agrointel'));

  @override
  int get schemaVersion => 1;

  Future<String?> readValue(String key) async =>
      (await (select(keyValues)..where((t) => t.key.equals(key))).getSingleOrNull())?.value;

  Future<void> writeValue(String key, String value) =>
      into(keyValues).insertOnConflictUpdate(KeyValuesCompanion.insert(key: key, value: value));

  Stream<int> watchPendingCount() {
    final count = outbox.seq.count();
    final query = selectOnly(outbox)
      ..addColumns([count])
      ..where(outbox.state.equals('pending'));
    return query.map((row) => row.read(count) ?? 0).watchSingle();
  }
}
