import 'dart:convert';

import 'package:http/http.dart' as http;

class F1ApiClient {
  F1ApiClient(String baseUrl) : _baseUrl = _normalizeBaseUrl(baseUrl);

  final String _baseUrl;

  static String _normalizeBaseUrl(String value) {
    final trimmed = value.trim();
    if (trimmed.isEmpty) {
      return 'http://127.0.0.1:8001';
    }

    final withScheme =
        trimmed.startsWith('http://') || trimmed.startsWith('https://')
        ? trimmed
        : 'http://$trimmed';
    return withScheme.endsWith('/')
        ? withScheme.substring(0, withScheme.length - 1)
        : withScheme;
  }

  Future<Map<String, dynamic>> postJson(
    String endpoint,
    Map<String, dynamic> payload,
  ) async {
    final uri = Uri.parse('$_baseUrl$endpoint');
    final response = await http.post(
      uri,
      headers: const {'Content-Type': 'application/json'},
      body: jsonEncode(payload),
    );
    return _decode(response);
  }

  Future<Map<String, dynamic>> getJson(
    String endpoint, {
    Map<String, String>? query,
  }) async {
    final uri = Uri.parse('$_baseUrl$endpoint').replace(queryParameters: query);
    final response = await http.get(uri);
    return _decode(response);
  }

  Map<String, dynamic> _decode(http.Response response) {
    dynamic body;
    try {
      body = jsonDecode(response.body);
    } catch (_) {
      body = response.body;
    }

    if (response.statusCode >= 400) {
      final detail = body is Map<String, dynamic>
          ? (body['detail'] ?? response.body)
          : response.body;
      throw Exception('HTTP ${response.statusCode}: $detail');
    }

    if (body is Map<String, dynamic>) {
      return body;
    }

    throw Exception('Unexpected API response');
  }
}
