import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import 'providers.dart';
import 'screens/account_screen.dart';
import 'screens/diagnosis_screen.dart';
import 'screens/field_screen.dart';
import 'screens/home_screen.dart';
import 'screens/login_screen.dart';
import 'screens/market_screen.dart';
import 'theme.dart';
import 'widgets/sync_indicator.dart';

final routerProvider = Provider<GoRouter>((ref) {
  final session = ValueNotifier<bool>(ref.read(sessionProvider).value ?? false);
  ref.listen(sessionProvider, (_, next) => session.value = next.value ?? false);
  ref.onDispose(session.dispose);
  return GoRouter(
    initialLocation: '/inicio',
    refreshListenable: session,
    redirect: (context, state) {
      final atLogin = state.matchedLocation == '/entrar';
      if (!session.value) return atLogin ? null : '/entrar';
      return atLogin ? '/inicio' : null;
    },
    routes: [
      GoRoute(path: '/entrar', builder: (context, state) => const LoginScreen()),
      StatefulShellRoute.indexedStack(
        builder: (context, state, shell) => AppShell(shell: shell),
        branches: [
          for (final route in [
            GoRoute(path: '/inicio', builder: (c, s) => const HomeScreen()),
            GoRoute(path: '/campo', builder: (c, s) => const FieldScreen()),
            GoRoute(path: '/diagnostico', builder: (c, s) => const DiagnosisScreen()),
            GoRoute(path: '/mercado', builder: (c, s) => const MarketScreen()),
            GoRoute(path: '/conta', builder: (c, s) => const AccountScreen()),
          ])
            StatefulShellBranch(routes: [route]),
        ],
      ),
    ],
  );
});

class AgroIntelApp extends ConsumerWidget {
  const AgroIntelApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final session = ref.watch(sessionProvider);
    if (session.isLoading) {
      return MaterialApp(
        theme: buildTheme(),
        home: const Scaffold(body: Center(child: CircularProgressIndicator())),
      );
    }
    return MaterialApp.router(
      title: 'AgroIntel',
      theme: buildTheme(),
      debugShowCheckedModeBanner: false,
      routerConfig: ref.watch(routerProvider),
    );
  }
}

/// Barra inferior com cinco destinos; a câmara é o elemento de maior destaque (AG-06 §3).
class AppShell extends StatelessWidget {
  const AppShell({super.key, required this.shell});

  final StatefulNavigationShell shell;

  static const titles = ['Início', 'Campo', 'Diagnóstico', 'Mercado', 'Conta'];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(titles[shell.currentIndex]), actions: const [SyncIndicator()]),
      body: shell,
      bottomNavigationBar: NavigationBar(
        selectedIndex: shell.currentIndex,
        onDestinationSelected: (i) => shell.goBranch(i, initialLocation: i == shell.currentIndex),
        destinations: [
          const NavigationDestination(icon: Icon(Icons.home_outlined), label: 'Início'),
          const NavigationDestination(icon: Icon(Icons.grass_outlined), label: 'Campo'),
          NavigationDestination(
            icon: Container(
              width: 56,
              height: 56,
              decoration: const BoxDecoration(color: AiColors.broto, shape: BoxShape.circle),
              child: const Icon(Icons.photo_camera, color: Colors.white, size: 28),
            ),
            label: 'Diagnóstico',
          ),
          const NavigationDestination(icon: Icon(Icons.storefront_outlined), label: 'Mercado'),
          const NavigationDestination(icon: Icon(Icons.person_outline), label: 'Conta'),
        ],
      ),
    );
  }
}
