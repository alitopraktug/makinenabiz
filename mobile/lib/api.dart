import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;
import 'package:web_socket_channel/web_socket_channel.dart';

import 'models.dart';

class ApiError implements Exception {
  const ApiError(this.message, this.status);
  final String message;

  /// Sunucuya hiç ulaşılamadıysa 0.
  final int status;

  /// Aynı istek sonra yeniden denenebilir.
  bool get isTemporary => status == 0 || status == 429 || status >= 500;

  @override
  String toString() => message;
}

class Api {
  Api(this.server, {http.Client? client}) : _client = client ?? http.Client();

  final String server;
  final http.Client _client;
  String? token;

  Future<dynamic> get(String path) => _send('GET', path);
  Future<dynamic> post(String path, Json body) => _send('POST', path, body);

  Future<dynamic> _send(String method, String path, [Json? body]) async {
    final http.Response response;
    try {
      final request = http.Request(method, Uri.parse('$server$path'));
      if (token != null) request.headers['Authorization'] = 'Bearer $token';
      if (body != null) {
        request.headers['Content-Type'] = 'application/json';
        request.body = jsonEncode(body);
      }
      response = await _client.send(request).then(http.Response.fromStream).timeout(const Duration(seconds: 12));
    } on Exception {
      throw const ApiError('Sunucuya ulaşılamıyor. Bağlantını kontrol et.', 0);
    }
    dynamic data;
    try {
      data = jsonDecode(utf8.decode(response.bodyBytes));
    } on FormatException {
      // Araya giren bir ağ sayfası JSON döndürmez; not gönderilmiş sayılmamalı.
      throw ApiError('Sunucudan beklenmeyen yanıt geldi.', response.statusCode < 400 ? 0 : response.statusCode);
    }
    if (response.statusCode >= 400) {
      final detail = data is Map ? data['detail'] : null;
      throw ApiError(detail is String ? detail : 'İşlem tamamlanamadı.', response.statusCode);
    }
    return data;
  }

  /// Canlı olaylar. Bağlantı koparsa akış biter; yeniden bağlanmak çağıranın işidir.
  Stream<Json> live() async* {
    final channel = WebSocketChannel.connect(Uri.parse('${server.replaceFirst('http', 'ws')}/live'));
    try {
      await channel.ready.timeout(const Duration(seconds: 12));
      channel.sink.add(token);
      await for (final message in channel.stream) {
        yield jsonDecode(message as String) as Json;
      }
    } on Exception {
      return;
    } finally {
      unawaited(channel.sink.close().catchError((_) {}));
    }
  }

  void close() => _client.close();
}

/// Kullanıcının yazdığı adresi düzeltir: "192.168.1.20:8000/" → "http://192.168.1.20:8000". Geçersizse null.
String? cleanServer(String input) {
  var text = input.trim();
  if (text.isEmpty || text.contains(RegExp(r'\s'))) return null;
  if (!text.contains('://')) text = 'http://$text';
  final uri = Uri.tryParse(text);
  if (uri == null || !uri.isScheme('http') && !uri.isScheme('https') || uri.host.isEmpty) return null;
  return text.replaceAll(RegExp(r'/+$'), '');
}
