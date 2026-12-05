import 'package:dio/dio.dart';
import 'package:drift/native.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:agrointel/app.dart';
import 'package:agrointel/data/api_client.dart';
import 'package:agrointel/data/database.dart';
import 'package:agrointel/data/field_repository.dart';
import 'package:agrointel/data/token_store.dart';
import 'package:agrointel/providers.dart';

import 'fake_server.dart';

/// PRD-18.3: testes de widgets dos ecrãs principais.
void main() {
  late AppDatabase db;
  late FakeServer server;

  setUp(() {
    db = AppDatabase(NativeDatabase.memory());
    server = FakeServer();
  });

  tearDown(() => db.close());

  Future<void> pumpApp(WidgetTester tester, {bool loggedIn = true}) async {
    final dio = Dio(BaseOptions(baseUrl: 'http://servidor.teste'))..httpClientAdapter = server;
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          databaseProvider.overrideWithValue(db),
          tokenStoreProvider.overrideWithValue(MemoryTokenStore(loggedIn ? {accessKey: 'token'} : {})),
          dioProvider.overrideWithValue(dio),
        ],
        child: const AgroIntelApp(),
      ),
    );
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 50)));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));
  }

  Future<void> settle(WidgetTester tester) async {
    for (var i = 0; i < 5; i++) {
      await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 20)));
      await tester.pump(const Duration(milliseconds: 50));
    }
  }

  Future<void> finish(WidgetTester tester) async {
    await tester.pumpWidget(const SizedBox());
    await tester.pump(const Duration(seconds: 1));
  }

  testWidgets('sem sessão mostra o ecrã Entrar com etiquetas visíveis', (tester) async {
    await pumpApp(tester, loggedIn: false);
    expect(find.text('Entrar'), findsOneWidget);
    expect(find.text('Telefone'), findsOneWidget);
    expect(find.text('Palavra-passe'), findsOneWidget);
    await tester.enterText(find.byType(TextField).first, '12');
    await tester.tap(find.text('Entrar'));
    await tester.pump();
    expect(find.textContaining('Número inválido'), findsOneWidget);
    await finish(tester);
  });

  testWidgets('barra inferior com cinco destinos e indicador de sincronização', (tester) async {
    await pumpApp(tester);
    for (final label in ['Início', 'Campo', 'Diagnóstico', 'Mercado', 'Conta']) {
      expect(find.text(label), findsWidgets, reason: label);
    }
    expect(find.byIcon(Icons.photo_camera), findsOneWidget);
    expect(find.text('Guardado no telemóvel'), findsOneWidget);
    await tester.tap(find.text('Guardado no telemóvel'));
    await settle(tester);
    expect(find.text('Sincronizado'), findsOneWidget);
    await finish(tester);
  });

  testWidgets('Campo lista explorações e campanhas guardadas no telemóvel', (tester) async {
    await tester.runAsync(() async {
      final repo = FieldRepository(db);
      final farm = await repo.createFarm(name: 'Lavra do Bailundo', provinceId: 10);
      final plot = await repo.createPlot(farmId: farm, name: 'Parcela A', areaHa: '1');
      await repo.createSeason(plotId: plot, cropId: 1);
    });
    await pumpApp(tester);
    await tester.tap(find.text('Campo').last);
    await settle(tester);
    expect(find.text('Lavra do Bailundo'), findsOneWidget);
    expect(find.text('Milho'), findsOneWidget);
    expect(find.text('Planeada'), findsOneWidget);
    expect(find.text('Nova exploração'), findsOneWidget);
    await tester.tap(find.text('Início').last);
    await settle(tester);
    expect(find.textContaining('registos guardados no telemóvel'), findsOneWidget);
    await finish(tester);
  });

  testWidgets('Diagnóstico mostra o botão da câmara em destaque', (tester) async {
    await pumpApp(tester);
    await tester.tap(find.text('Diagnóstico').last);
    await settle(tester);
    expect(find.text('Tirar fotografia'), findsOneWidget);
    expect(find.text('Escolher da galeria'), findsOneWidget);
    await finish(tester);
  });

  testWidgets('Mercado lista anúncios e Conta permite sair', (tester) async {
    await pumpApp(tester);
    await tester.tap(find.text('Mercado').last);
    await settle(tester);
    expect(find.text('Milho seco'), findsOneWidget);
    await tester.tap(find.text('Conta').last);
    await settle(tester);
    expect(find.text('Sincronizar agora'), findsOneWidget);
    await tester.tap(find.text('Sair'));
    await settle(tester);
    expect(find.text('Palavra-passe'), findsOneWidget);
    await finish(tester);
  });
}
