import 'dart:convert';

import 'package:dio/dio.dart';

import 'api_client.dart';
import 'database.dart';

class CatalogItem {
  const CatalogItem(this.id, this.name, [this.code = '']);
  final int id;
  final String name;
  final String code;
}

class Catalog {
  const Catalog(this.crops, this.provinces);
  final List<CatalogItem> crops;
  final List<CatalogItem> provinces;
  static const empty = Catalog([], []);
}

/// Culturas e províncias: lidas da API quando há rede e guardadas para uso offline.
class CatalogRepository {
  CatalogRepository(this.db, this.api);
  final AppDatabase db;
  final ApiClient api;
  static const _key = 'catalog';

  Future<Catalog> load() async {
    try {
      final crops = await api.dio.get<List<dynamic>>('/api/v1/farms/crops/');
      final provinces = await api.dio.get<List<dynamic>>('/api/v1/geo/provinces/');
      final raw = {'crops': crops.data, 'provinces': provinces.data};
      await db.writeValue(_key, jsonEncode(raw));
      return _parse(raw);
    } on DioException {
      final cached = await db.readValue(_key);
      return cached == null ? Catalog.empty : _parse((jsonDecode(cached) as Map).cast<String, dynamic>());
    }
  }

  Catalog _parse(Map<String, dynamic> raw) {
    List<CatalogItem> items(String key) => [
      for (final item in (raw[key] as List<dynamic>? ?? const []).cast<Map<String, dynamic>>())
        CatalogItem(item['id'] as int, item['name'] as String, (item['code'] as String?) ?? ''),
    ];
    return Catalog(items('crops'), items('provinces'));
  }
}
