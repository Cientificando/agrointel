import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../providers.dart';

final listingsProvider = FutureProvider<List<Map<String, dynamic>>>((ref) => ref.watch(apiProvider).listings());

/// Mercado: anúncios ativos (precisa de rede).
class MarketScreen extends ConsumerWidget {
  const MarketScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final listings = ref.watch(listingsProvider);
    return RefreshIndicator(
      onRefresh: () => ref.refresh(listingsProvider.future),
      child: listings.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (_, _) => ListView(
          children: const [
            Padding(padding: EdgeInsets.all(24), child: Text('Sem rede. Puxe para baixo para tentar de novo.')),
          ],
        ),
        data: (items) => items.isEmpty
            ? ListView(
                children: const [Padding(padding: EdgeInsets.all(24), child: Text('Sem anúncios ativos.'))],
              )
            : ListView(
                padding: const EdgeInsets.all(16),
                children: [
                  for (final item in items)
                    Card(
                      child: ListTile(
                        title: Text(item['title'] as String),
                        subtitle: Text(
                          '${item['quantity']} ${item['unit']}'
                          '${item['price_kz'] != null ? ' · ${item['price_kz']} Kz/${item['unit']}' : ''}',
                        ),
                      ),
                    ),
                ],
              ),
      ),
    );
  }
}
