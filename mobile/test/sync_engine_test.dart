import 'package:dio/dio.dart';
import 'package:drift/native.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:agrointel/core/ids.dart';
import 'package:agrointel/data/api_client.dart';
import 'package:agrointel/data/database.dart';
import 'package:agrointel/data/field_repository.dart';
import 'package:agrointel/data/token_store.dart';
import 'package:agrointel/sync/sync_engine.dart';

import 'fake_server.dart';

void main() {
  late AppDatabase db;
  late FakeServer server;
  late SyncEngine engine;
  late FieldRepository repo;

  setUp(() {
    db = AppDatabase(NativeDatabase.memory());
    server = FakeServer();
    final dio = Dio(BaseOptions(baseUrl: 'http://servidor.teste'))..httpClientAdapter = server;
    engine = SyncEngine(db, ApiClient(dio, MemoryTokenStore({accessKey: 'token'})));
    repo = FieldRepository(db);
  });

  tearDown(() async {
    await engine.dispose();
    await db.close();
  });

  Future<int> pending() => db.watchPendingCount().first;

  test('PRD-18.1: campanha criada sem rede aparece no servidor depois de sincronizar', () async {
    server.online = false;
    final farmId = await repo.createFarm(name: 'Lavra do Bailundo', provinceId: 10);
    final plotId = await repo.createPlot(farmId: farmId, name: 'Parcela A', areaHa: '1.5');
    final seasonId = await repo.createSeason(plotId: plotId, cropId: 1, plantingDate: '2026-11-20');

    expect(await engine.sync(), SyncStatus.savedLocally);
    expect(await pending(), 3);
    expect(server.pushed, isEmpty);

    server.online = true;
    expect(await engine.sync(), SyncStatus.synced);
    expect(await pending(), 0);
    expect(server.pushed.map((op) => op['entity']), ['farm', 'plot', 'season']);
    final season = server.records[seasonId]!;
    expect(season['data'], containsPair('plot', plotId));
    expect(season['data'], containsPair('crop', 1));
    expect(await db.readValue('sync_cursor'), 'cursor-3');
  });

  test('PRD-15.2: versão do servidor vence quando o resultado é "stale"', () async {
    final farmId = await repo.createFarm(name: 'Nome antigo', provinceId: 10);
    server.resultFor = (op) => {
      'op_id': op['op_id'],
      'entity': 'farm',
      'id': op['id'],
      'status': 'stale',
      'server': {
        'entity': 'farm',
        'id': op['id'],
        'updated_at': '2027-02-01T00:00:00Z',
        'deleted': false,
        'data': {'name': 'Nome do servidor', 'province': 10},
      },
    };
    await engine.sync();
    final farm = await (db.select(db.farms)..where((t) => t.id.equals(farmId))).getSingle();
    expect(farm.name, 'Nome do servidor');
    expect(await pending(), 0);
  });

  test('erros por operação ficam visíveis e não bloqueiam as restantes', () async {
    await repo.createFarm(name: 'Má', provinceId: 999);
    await repo.createFarm(name: 'Boa', provinceId: 10);
    server.resultFor = (op) => (op['data'] as Map)['name'] == 'Má'
        ? {'op_id': op['op_id'], 'entity': 'farm', 'id': op['id'], 'status': 'error', 'detail': 'Inválida.'}
        : null;
    expect(await engine.sync(), SyncStatus.error);
    final failed = await (db.select(db.outbox)..where((t) => t.state.equals('error'))).get();
    expect(failed.single.error, 'Inválida.');
    expect(server.records.values.single['data'], containsPair('name', 'Boa'));
  });

  test('eliminações vindas do servidor marcam o registo local', () async {
    server.records['f1'] = {
      'entity': 'farm',
      'id': 'f1',
      'updated_at': '2027-01-01T00:00:00Z',
      'deleted': true,
      'data': {'name': 'Antiga', 'province': 10},
    };
    await engine.sync();
    final farm = await (db.select(db.farms)..where((t) => t.id.equals('f1'))).getSingle();
    expect(farm.deleted, isTrue);
    expect(await repo.watchFarms().first, isEmpty);
  });

  test('UUID v4 e telefone angolano', () {
    expect(RegExp(r'^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$').hasMatch(uuidV4()), isTrue);
    expect(normalizePhone('923 456 789'), '+244923456789');
    expect(normalizePhone('00244923456789'), '+244923456789');
    expect(normalizePhone('12345'), isNull);
  });
}
