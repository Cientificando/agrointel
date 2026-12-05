import 'dart:convert';
import 'dart:typed_data';

import 'package:dio/dio.dart';

/// Servidor simulado da API (`/api/v1`) para testes: sem rede real.
class FakeServer implements HttpClientAdapter {
  bool online = true;
  final List<Map<String, dynamic>> pushed = [];
  final Map<String, Map<String, dynamic>> records = {};
  Map<String, dynamic>? Function(Map<String, dynamic> op)? resultFor;
  int _clock = 0;

  String _now() => DateTime.utc(2027, 1, 1).add(Duration(seconds: ++_clock)).toIso8601String();

  @override
  Future<ResponseBody> fetch(RequestOptions options, Stream<Uint8List>? requestStream, Future<void>? cancel) async {
    if (!online) {
      throw DioException.connectionError(requestOptions: options, reason: 'Sem rede (simulado)');
    }
    final path = options.path;
    Object? body;
    if (path.endsWith('/sync/push')) {
      final ops = ((options.data as Map)['operations'] as List).cast<Map<String, dynamic>>();
      body = {
        'results': [for (final op in ops) resultFor?.call(op) ?? apply(op)],
      };
    } else if (path.endsWith('/sync/pull')) {
      body = {'changes': records.values.toList(), 'next_cursor': 'cursor-${records.length}', 'has_more': false};
    } else if (path.endsWith('/auth/token/')) {
      body = {'access': 'novo-access', 'refresh': 'novo-refresh'};
    } else if (path.endsWith('/farms/crops/')) {
      body = [
        {'id': 1, 'name': 'Milho', 'code': 'milho'},
      ];
    } else if (path.endsWith('/geo/provinces/')) {
      body = [
        {'id': 10, 'name': 'Huambo', 'code': 'huambo'},
      ];
    } else if (path.endsWith('/marketplace/listings/')) {
      body = {
        'results': [
          {'title': 'Milho seco', 'quantity': '2000.00', 'unit': 'kg', 'price_kz': '250.00'},
        ],
      };
    } else {
      return ResponseBody.fromString('{"detail":"não encontrado"}', 404, headers: _json);
    }
    return ResponseBody.fromString(jsonEncode(body), 200, headers: _json);
  }

  Map<String, dynamic> apply(Map<String, dynamic> op) {
    pushed.add(op);
    records[op['id'] as String] = {
      'entity': op['entity'],
      'id': op['id'],
      'updated_at': _now(),
      'deleted': op['action'] == 'delete',
      'data': op['data'],
    };
    return {'op_id': op['op_id'], 'entity': op['entity'], 'id': op['id'], 'status': 'applied'};
  }

  static const _json = {
    Headers.contentTypeHeader: [Headers.jsonContentType],
  };

  @override
  void close({bool force = false}) {}
}
