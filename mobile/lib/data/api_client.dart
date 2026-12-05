import 'dart:typed_data';

import 'package:dio/dio.dart';

import 'token_store.dart';

const accessKey = 'access';
const refreshKey = 'refresh';

/// Cliente da API única `/api/v1` (ADR-002), com JWT e renovação automática do token.
class ApiClient {
  ApiClient(this.dio, this.tokens) {
    dio.interceptors.add(
      QueuedInterceptorsWrapper(
        onRequest: (options, handler) async {
          final token = await tokens.read(accessKey);
          if (token != null && !options.path.contains('/auth/')) {
            options.headers['Authorization'] = 'Bearer $token';
          }
          handler.next(options);
        },
        onError: (error, handler) async {
          final retried = error.requestOptions.extra['retried'] == true;
          if (error.response?.statusCode == 401 && !retried && await _refresh()) {
            final options = error.requestOptions..extra['retried'] = true;
            options.headers['Authorization'] = 'Bearer ${await tokens.read(accessKey)}';
            return handler.resolve(await dio.fetch<dynamic>(options));
          }
          handler.next(error);
        },
      ),
    );
  }

  final Dio dio;
  final TokenStore tokens;

  Future<bool> _refresh() async {
    final refresh = await tokens.read(refreshKey);
    if (refresh == null) return false;
    try {
      final res = await dio.post<Map<String, dynamic>>('/api/v1/auth/token/refresh/', data: {'refresh': refresh});
      await _store(res.data!);
      return true;
    } on DioException {
      return false;
    }
  }

  Future<void> _store(Map<String, dynamic> data) async {
    await tokens.write(accessKey, data['access'] as String);
    if (data['refresh'] != null) await tokens.write(refreshKey, data['refresh'] as String);
  }

  Future<void> login(String phone, String password) async {
    final res = await dio.post<Map<String, dynamic>>(
      '/api/v1/auth/token/',
      data: {'phone': phone, 'password': password},
    );
    await _store(res.data!);
  }

  Future<List<Map<String, dynamic>>> push(List<Map<String, dynamic>> operations) async {
    final res = await dio.post<Map<String, dynamic>>('/api/v1/sync/push', data: {'operations': operations});
    return (res.data!['results'] as List<dynamic>).cast<Map<String, dynamic>>();
  }

  Future<Map<String, dynamic>> pull(String? since, {int limit = 200}) async {
    final res = await dio.get<Map<String, dynamic>>(
      '/api/v1/sync/pull',
      queryParameters: {'since': since ?? '', 'limit': limit},
    );
    return res.data!;
  }

  Future<List<Map<String, dynamic>>> listings() async {
    final res = await dio.get<Map<String, dynamic>>('/api/v1/marketplace/listings/');
    return (res.data!['results'] as List<dynamic>).cast<Map<String, dynamic>>();
  }

  Future<Map<String, dynamic>> uploadDiagnosis(Uint8List jpeg, {String? cropCode}) async {
    final form = FormData.fromMap({
      'image': MultipartFile.fromBytes(jpeg, filename: 'diagnostico.jpg', contentType: DioMediaType('image', 'jpeg')),
      'crop': ?cropCode,
    });
    final res = await dio.post<Map<String, dynamic>>('/api/v1/diagnosis/', data: form);
    return res.data!;
  }
}
