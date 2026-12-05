import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'config.dart';
import 'data/api_client.dart';
import 'data/catalog.dart';
import 'data/database.dart';
import 'data/field_repository.dart';
import 'data/token_store.dart';
import 'sync/sync_engine.dart';

/// Dependências da app. Os testes substituem-nas com `ProviderScope(overrides: ...)`.
final databaseProvider = Provider<AppDatabase>((ref) {
  final db = AppDatabase.onDevice();
  ref.onDispose(db.close);
  return db;
});

final tokenStoreProvider = Provider<TokenStore>((ref) => const SecureTokenStore());

final dioProvider = Provider<Dio>(
  (ref) => Dio(BaseOptions(baseUrl: apiUrl, connectTimeout: const Duration(seconds: 10))),
);

final apiProvider = Provider<ApiClient>((ref) => ApiClient(ref.watch(dioProvider), ref.watch(tokenStoreProvider)));

final syncEngineProvider = Provider<SyncEngine>((ref) {
  final engine = SyncEngine(ref.watch(databaseProvider), ref.watch(apiProvider));
  ref.onDispose(engine.dispose);
  return engine;
});

final fieldRepositoryProvider = Provider<FieldRepository>((ref) => FieldRepository(ref.watch(databaseProvider)));

final syncStatusProvider = StreamProvider<SyncStatus>((ref) async* {
  final engine = ref.watch(syncEngineProvider);
  yield engine.status;
  yield* engine.statusStream;
});

final pendingCountProvider = StreamProvider<int>((ref) => ref.watch(databaseProvider).watchPendingCount());

final farmsProvider = StreamProvider<List<Farm>>((ref) => ref.watch(fieldRepositoryProvider).watchFarms());

final seasonsProvider = StreamProvider<List<Season>>((ref) => ref.watch(fieldRepositoryProvider).watchSeasons());

/// Sessão: verdadeiro quando há token guardado.
class SessionController extends AsyncNotifier<bool> {
  @override
  Future<bool> build() async => await ref.read(tokenStoreProvider).read(accessKey) != null;

  Future<void> login(String phone, String password) async {
    await ref.read(apiProvider).login(phone, password);
    state = const AsyncData(true);
  }

  Future<void> logout() async {
    await ref.read(tokenStoreProvider).clear();
    state = const AsyncData(false);
  }
}

final sessionProvider = AsyncNotifierProvider<SessionController, bool>(SessionController.new);

final catalogProvider = FutureProvider<Catalog>(
  (ref) => CatalogRepository(ref.watch(databaseProvider), ref.watch(apiProvider)).load(),
);
