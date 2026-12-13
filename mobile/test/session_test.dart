import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:makinenabiz/advice.dart';
import 'package:makinenabiz/api.dart';
import 'package:makinenabiz/models.dart';
import 'package:makinenabiz/session.dart';
import 'package:makinenabiz/store.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'fake_server.dart';

const address = 'http://sunucu.test';

void main() {
  late FakeServer server;

  Future<Session> start() async {
    final session = Session(await Store.open(), client: server.client, useLive: false);
    addTearDown(session.dispose);
    await session.restore();
    if (session.user != null) await session.sync();
    return session;
  }

  Future<Session> signedIn() async {
    final session = await start();
    await session.login(address, 'a@b.test', 'sifre');
    await session.sync();
    return session;
  }

  setUp(() {
    TestWidgetsFlutterBinding.ensureInitialized();
    SharedPreferences.setMockInitialValues({});
    FlutterSecureStorage.setMockInitialValues({});
    server = FakeServer();
  });

  test('kritik iş önce gelir', () async {
    final session = await signedIn();
    expect(session.openOrders.map((order) => order.machineName), ['Kompresör', 'Motor 1']);
  });

  test('bağlantı yokken yazılan not uygulama kapansa da kalır ve sonra bir kez gönderilir', () async {
    final session = await signedIn();
    server.offline = true;
    await session.complete(session.order(1)!, '  Rulman değiştirildi ');
    expect(session.pending[1]!.note, 'Rulman değiştirildi');
    expect(session.openOrders.map((order) => order.id), [2]);

    final reopened = await start();
    expect(reopened.online, isFalse);
    expect(reopened.order(1)!.machineName, 'Motor 1', reason: 'işler bağlantı olmadan da görünür');
    expect(reopened.pending.keys, [1]);

    server.offline = false;
    await reopened.sync();
    await reopened.sync();
    expect(reopened.pending, isEmpty);
    expect(reopened.finishedOrders.single.note, 'Rulman değiştirildi');
    expect(server.completeRequests, 1);
  });

  test('sunucu kaydedip yanıtı kaybolursa ikinci deneme hata göstermez', () async {
    final session = await signedIn();
    server.loseResponse = true;
    await session.complete(session.order(1)!, 'Yağlama yapıldı');
    expect(session.pending[1]!.problem, isNull);

    server.loseResponse = false;
    await session.sync();
    expect(session.pending, isEmpty);
    expect(server.completeRequests, 2);
  });

  test('iş başka notla kapatılmışsa not silinmez, nedeni gösterilir ve yeniden denenmez', () async {
    final session = await signedIn();
    server.orders.first['note'] = 'Panelden kapatıldı';
    await session.complete(session.order(1)!, 'Rulman değiştirildi');
    expect(session.pending[1]!.problem, 'Bu iş emri zaten tamamlanmış.');
    await session.sync();
    expect(server.completeRequests, 1);
    await session.discard(1);
    expect((await start()).pending, isEmpty);
  });

  test('oturum dolunca not korunur ve yalnızca yazan kişi girince gönderilir', () async {
    final session = await signedIn();
    server.expired = true;
    await session.complete(session.order(1)!, 'Rulman değiştirildi');
    expect(session.user, isNull);
    expect(session.loginMessage, contains('notlar duruyor'));

    server
      ..expired = false
      ..userId = 3;
    await session.login(address, 'baska@b.test', 'sifre');
    await session.sync();
    expect(server.completeRequests, 0);
    await session.logout();

    server.userId = 2;
    await session.login(address, 'a@b.test', 'sifre');
    await session.sync();
    expect(server.completeRequests, 1);
    expect(session.pending, isEmpty);
  });

  test('Wi-Fi giriş sayfası gönderilmiş sayılmaz', () async {
    final session = await signedIn();
    server.wifiLoginPage = true;
    await session.complete(session.order(1)!, 'Rulman değiştirildi');
    expect(session.pending[1]!.problem, isNull);
    expect(session.online, isFalse);
  });

  test('yönetici hesabı bu uygulamaya alınmaz', () async {
    server.role = 'admin';
    final session = await start();
    await expectLater(session.login(address, 'a@b.test', 'sifre'), throwsA(isA<ApiError>()));
    expect(session.user, isNull);
    expect((await start()).user, isNull);
  });

  test('yeni ölçüm halkaya eklenir, yeni çalıştırma halkayı baştan başlatır', () {
    final now = DateTime(2026, 12, 13);
    final sensor = Sensor.fromJson((FakeServer.machine(1)['sensors'] as List).first, now);
    expect(sensor.isSilent(now), isFalse);
    expect(sensor.isSilent(now.add(const Duration(seconds: 58))), isTrue);
    expect(sensor.withReading({'run_id': 'a', 'rms': .2}, now).trend, [.08, .12, .17, .2]);
    expect(sensor.withReading({'run_id': 'a', 'rms': null}, now).trend, [.08, .12, .17]);
    expect(sensor.withReading({'run_id': 'b', 'rms': .2}, now).trend, [.2]);
  });

  test('sunucu adresi düzeltilir', () {
    expect(cleanServer(' 192.168.1.20:8000/ '), 'http://192.168.1.20:8000');
    expect(cleanServer('https://bakim.example'), 'https://bakim.example');
    for (final wrong in ['', '   ', 'ftp://a', 'http://', 'iki kelime']) {
      expect(cleanServer(wrong), isNull, reason: wrong);
    }
  });

  test('hazır notlar Türkçe harfleri bozmadan eklenir ve çıkarılır', () {
    expect(toggleNote('', 'Yağlama yapıldı'), 'Yağlama yapıldı');
    final both = toggleNote('Yağlama yapıldı', 'Isıtıcı onarıldı');
    expect(both, 'Yağlama yapıldı, ısıtıcı onarıldı');
    expect(isInNote(both, 'Isıtıcı onarıldı'), isTrue);
    expect(toggleNote(both, 'Yağlama yapıldı'), 'Isıtıcı onarıldı');
    expect(toggleNote('Yağlama yapıldı', 'Yağlama yapıldı'), '');
    expect(toggleNote('Elle yazdım, yağlama yapıldı', 'Yağlama yapıldı'), 'Elle yazdım');
  });
}
