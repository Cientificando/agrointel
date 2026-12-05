import 'package:drift/drift.dart' show BooleanExpressionOperators;
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../data/catalog.dart';
import '../data/database.dart';
import '../providers.dart';

/// Campo: explorações e campanhas. Tudo é gravado primeiro no telemóvel (offline-first).
class FieldScreen extends ConsumerWidget {
  const FieldScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final farms = ref.watch(farmsProvider).value ?? const <Farm>[];
    final seasons = ref.watch(seasonsProvider).value ?? const <Season>[];
    final catalog = ref.watch(catalogProvider).value ?? Catalog.empty;
    String cropName(int id) =>
        catalog.crops.firstWhere((c) => c.id == id, orElse: () => CatalogItem(id, 'Cultura $id')).name;
    return Scaffold(
      body: farms.isEmpty
          ? const Center(
              child: Padding(padding: EdgeInsets.all(24), child: Text('Ainda não registou explorações.')),
            )
          : ListView(
              padding: const EdgeInsets.all(16),
              children: [
                for (final farm in farms)
                  Card(
                    child: Padding(
                      padding: const EdgeInsets.all(12),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(farm.name, style: Theme.of(context).textTheme.titleMedium),
                          const SizedBox(height: 8),
                          _FarmSeasons(farm: farm, seasons: seasons, cropName: cropName),
                          Align(
                            alignment: Alignment.centerLeft,
                            child: OutlinedButton.icon(
                              onPressed: () => _newSeason(context, ref, farm, catalog),
                              icon: const Icon(Icons.add),
                              label: const Text('Nova campanha'),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
              ],
            ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => _newFarm(context, ref, catalog),
        icon: const Icon(Icons.add),
        label: const Text('Nova exploração'),
      ),
    );
  }

  Future<void> _newFarm(BuildContext context, WidgetRef ref, Catalog catalog) async {
    final name = TextEditingController();
    int? province = catalog.provinces.isEmpty ? null : catalog.provinces.first.id;
    final ok = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      builder: (context) => _Sheet(
        title: 'Nova exploração',
        children: [
          TextField(
            controller: name,
            decoration: const InputDecoration(labelText: 'Nome da exploração'),
          ),
          const SizedBox(height: 12),
          DropdownButtonFormField<int>(
            initialValue: province,
            decoration: const InputDecoration(labelText: 'Província'),
            items: [for (final p in catalog.provinces) DropdownMenuItem(value: p.id, child: Text(p.name))],
            onChanged: (v) => province = v,
          ),
        ],
      ),
    );
    if (ok == true && name.text.trim().isNotEmpty && province != null) {
      await ref.read(fieldRepositoryProvider).createFarm(name: name.text.trim(), provinceId: province!);
      ref.read(syncEngineProvider).sync();
    }
  }

  Future<void> _newSeason(BuildContext context, WidgetRef ref, Farm farm, Catalog catalog) async {
    final plotName = TextEditingController(text: 'Parcela 1');
    final area = TextEditingController(text: '1');
    int? crop = catalog.crops.isEmpty ? null : catalog.crops.first.id;
    final ok = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      builder: (context) => _Sheet(
        title: 'Nova campanha',
        children: [
          TextField(
            controller: plotName,
            decoration: const InputDecoration(labelText: 'Parcela'),
          ),
          const SizedBox(height: 12),
          TextField(
            controller: area,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            decoration: const InputDecoration(labelText: 'Área', suffixText: 'ha'),
          ),
          const SizedBox(height: 12),
          DropdownButtonFormField<int>(
            initialValue: crop,
            decoration: const InputDecoration(labelText: 'Cultura'),
            items: [for (final c in catalog.crops) DropdownMenuItem(value: c.id, child: Text(c.name))],
            onChanged: (v) => crop = v,
          ),
        ],
      ),
    );
    final areaHa = area.text.replaceAll(',', '.').trim();
    if (ok == true && crop != null && (double.tryParse(areaHa) ?? 0) > 0) {
      final repo = ref.read(fieldRepositoryProvider);
      final plotId = await repo.createPlot(farmId: farm.id, name: plotName.text.trim(), areaHa: areaHa);
      await repo.createSeason(
        plotId: plotId,
        cropId: crop!,
        plantingDate: DateTime.now().toIso8601String().substring(0, 10),
      );
      ref.read(syncEngineProvider).sync();
    }
  }
}

class _FarmSeasons extends ConsumerWidget {
  const _FarmSeasons({required this.farm, required this.seasons, required this.cropName});
  final Farm farm;
  final List<Season> seasons;
  final String Function(int) cropName;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final db = ref.watch(databaseProvider);
    return StreamBuilder<List<Plot>>(
      stream: (db.select(db.plots)..where((t) => t.farmId.equals(farm.id) & t.deleted.equals(false))).watch(),
      builder: (context, snapshot) {
        final plotIds = {for (final p in snapshot.data ?? const <Plot>[]) p.id};
        final mine = seasons.where((s) => plotIds.contains(s.plotId)).toList();
        if (mine.isEmpty) return const Text('Sem campanhas.');
        return Column(
          children: [
            for (final s in mine)
              ListTile(
                contentPadding: EdgeInsets.zero,
                leading: const Icon(Icons.eco_outlined),
                title: Text(cropName(s.cropId)),
                trailing: Chip(label: Text(_statusLabel(s.status))),
              ),
          ],
        );
      },
    );
  }
}

/// Etiqueta de estado sempre com palavra, nunca só cor (AG-06 §5).
String _statusLabel(String status) => switch (status) {
  'active' => 'Em curso',
  'harvested' => 'Colhida',
  'lost' => 'Perdida',
  _ => 'Planeada',
};

class _Sheet extends StatelessWidget {
  const _Sheet({required this.title, required this.children});
  final String title;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: EdgeInsets.fromLTRB(24, 24, 24, 24 + MediaQuery.of(context).viewInsets.bottom),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(title, style: Theme.of(context).textTheme.titleLarge),
          const SizedBox(height: 16),
          ...children,
          const SizedBox(height: 16),
          FilledButton(onPressed: () => Navigator.pop(context, true), child: const Text('Guardar')),
        ],
      ),
    );
  }
}
