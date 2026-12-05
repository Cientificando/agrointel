# AgroIntel · App do produtor (Flutter)

App offline-first (AG-06 §2–3 e §7): cada registo é gravado primeiro no telemóvel (drift/SQLite) e numa fila de operações; o motor de sincronização envia a fila para `POST /api/v1/sync/push` e recebe alterações de `GET /api/v1/sync/pull` (AG-02 §3). O indicador de sincronização está sempre visível na barra superior.

```powershell
cd mobile
flutter pub get
flutter run --dart-define=API_URL=http://10.0.2.2:8000   # emulador Android → Django local
flutter analyze
flutter test
```

- Barra inferior: Início, Campo, Diagnóstico (câmara em destaque), Mercado e Conta.
- Fotografias reduzidas no telemóvel antes do envio (≤ 1280 px, JPEG 80%).
- Tokens JWT no armazenamento seguro (`flutter_secure_storage`).
- O código da base local (`lib/data/database.g.dart`) é gerado: `dart run build_runner build --force-jit`.

**Windows com acentos no caminho do utilizador.** O `flutter analyze` e o `build_runner` (modo AOT) falham com caminhos não-ASCII (ex.: `Budimbo Já`). Use `--force-jit` no `build_runner` e corra o `flutter analyze` a partir de uma unidade virtual: `subst T: "<pasta do repositório>"`, `cd T:\mobile`, `flutter analyze`, `subst T: /D`. O `dart analyze` e o `flutter test` funcionam no caminho normal.
