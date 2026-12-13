import 'dart:convert';

import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

/// Gerçek API'nin iş kapatma kurallarını taklit eder. Kuralların kendisi backend testlerinde sınanır.
class FakeServer {
  bool offline = false;
  bool loseResponse = false;
  bool expired = false;
  bool wifiLoginPage = false;
  String role = 'technician';
  int userId = 2;
  int completeRequests = 0;

  late final orders = [order(1, 'Motor 1'), order(2, 'Kompresör', signal: 'temperature', severity: 'critical')];

  late final client = MockClient((request) async {
    if (offline) throw http.ClientException('bağlantı yok');
    if (wifiLoginPage) return http.Response('<html>Wi-Fi login</html>', 200);
    final path = request.url.path;
    if (path == '/auth/login') {
      return _json({
        'token': 'anahtar',
        'user': {'id': userId, 'name': 'Demo Teknisyen', 'role': role},
      });
    }
    if (expired) return _json({'detail': 'Oturum geçersiz veya süresi dolmuş.'}, 401);
    if (path == '/work-orders') return _json(orders);
    if (path == '/machines') return _json([machine(1), machine(2)]);

    completeRequests++;
    final item = orders.firstWhere((order) => path == '/work-orders/${order['id']}/complete');
    final note = jsonDecode(request.body)['note'];
    if (item['note'] != null && item['note'] != note) {
      return _json({'detail': 'Bu iş emri zaten tamamlanmış.'}, 409);
    }
    item['note'] = note;
    item['completed_at'] ??= '2026-12-13T10:00:00Z';
    if (loseResponse) throw http.ClientException('yanıt gelmeden koptu');
    return _json(item);
  });

  static Map<String, dynamic> order(int id, String name, {String signal = 'rms', String severity = 'warning'}) => {
    'id': id,
    'machine_id': id,
    'machine_name': name,
    'location': 'Üretim hattı A',
    'sensor_id': id,
    'sensor_name': 'Rulman titreşimi',
    'reason': 'Titreşim art arda 3 ölçümde 0,15 sınırını aştı (son değer 0,171).',
    'signal': signal,
    'severity': severity,
    'created_at': '2026-12-13T09:00:00Z',
    'note': null,
    'completed_at': null,
  };

  static Map<String, dynamic> machine(int id) => {
    'id': id,
    'sensors': [
      {
        'id': id,
        'measure': 'rms',
        'warning_limit': .15,
        'critical_limit': .25,
        'run_id': 'a',
        'trend': [.08, .12, .17],
        'data_age_seconds': 3.0,
      },
    ],
  };

  static http.Response _json(Object body, [int status = 200]) =>
      http.Response.bytes(utf8.encode(jsonEncode(body)), status, headers: {'content-type': 'application/json'});
}
