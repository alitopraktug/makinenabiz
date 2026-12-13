import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

import 'api.dart';
import 'models.dart';
import 'store.dart';

/// Uygulamanın tek durum kaynağı: oturum, işler, makineler ve gönderilmeyi bekleyen notlar.
///
/// Bitirilen iş önce telefona yazılır, sonra gönderilir. Uygulama kapansa veya bağlantı kopsa da not kaybolmaz.
class Session extends ChangeNotifier {
  Session(this._store, {this._client, this._useLive = true}) : _api = Api(_store.server ?? defaultServer, client: _client);

  static const defaultServer = String.fromEnvironment('API_URL', defaultValue: 'http://10.0.2.2:8000');

  final Store _store;
  final http.Client? _client;
  final bool _useLive;
  Api _api;

  User? user;
  List<WorkOrder> orders = [];
  Map<int, Machine> machines = {};
  Map<int, PendingNote> pending = {};
  DateTime? updatedAt;
  bool online = false;

  /// Giriş ekranında gösterilen not, örneğin oturum süresi dolduğunda.
  String? loginMessage;

  final _messages = StreamController<String>.broadcast();
  Stream<String> get messages => _messages.stream;

  StreamSubscription<Json>? _live;
  Timer? _retry;
  Timer? _tick;
  int _failures = 0;
  Future<void>? _syncing;
  bool _syncAgain = false;
  bool _disposed = false;

  String get server => _api.server;
  // Kuyruk sunucuya ve kişiye aittir; aynı telefondan başkası girerse notlar karışmaz.
  String get _owner => '$server|${user!.id}';

  List<WorkOrder> get openOrders {
    final list = orders.where((order) => order.isOpen && !pending.containsKey(order.id)).toList();
    return list..sort((a, b) => a.critical == b.critical ? a.createdAt.compareTo(b.createdAt) : (a.critical ? -1 : 1));
  }

  List<WorkOrder> get finishedOrders =>
      orders.where((order) => !order.isOpen).toList()..sort((a, b) => b.completedAt!.compareTo(a.completedAt!));

  WorkOrder? order(int id) => orders.where((order) => order.id == id).firstOrNull;

  Sensor? sensorOf(WorkOrder order) =>
      machines[order.machineId]?.sensors.where((sensor) => sensor.id == order.sensorId).firstOrNull;

  // --- Oturum

  Future<void> restore() async {
    final token = await _store.readToken();
    final saved = _store.read('user');
    if (token == null || saved == null) return;
    _api.token = token;
    user = User.fromJson(saved);
    _open();
  }

  Future<void> login(String address, String email, String password) async {
    final api = Api(address, client: _client);
    final Json data = await api.post('/auth/login', {'email': email.trim(), 'password': password});
    final person = User.fromJson(data['user']);
    if (person.role != 'technician') {
      throw const ApiError('Bu uygulama teknisyenler için. Yönetici işlemleri web panelinde.', 403);
    }
    api.token = data['token'];
    await _store.setServer(address);
    await _store.writeToken(api.token);
    await _store.write('user', person.toJson());
    _api = api;
    user = person;
    loginMessage = null;
    _open();
  }

  void _open() {
    final box = _store.read('outbox|$_owner');
    pending = {for (final item in box?['notes'] ?? []) item['order_id'] as int: PendingNote.fromJson(item)};
    final cache = _store.read('cache|$_owner');
    if (cache != null) _apply(cache['orders'], cache['machines'], DateTime.parse(cache['at']));
    notifyListeners();
    // Veri kesilince "Veri gelmiyor" yazısı, yeni olay gelmeden de görünmeli.
    _tick = Timer.periodic(const Duration(seconds: 15), (_) => notifyListeners());
    unawaited(sync());
    _connect();
  }

  /// Çıkışta kuyruk silinmez: not yazan kişi yeniden girince gönderilir.
  Future<void> logout([String? message]) async {
    if (user == null) return;
    final owner = _owner;
    _stopLive();
    _tick?.cancel();
    user = null;
    _api = Api(server, client: _client);
    orders = [];
    machines = {};
    pending = {};
    updatedAt = null;
    online = false;
    loginMessage = message;
    notifyListeners();
    await _store.writeToken(null);
    await _store.remove('user');
    await _store.remove('cache|$owner');
  }

  // --- Eşitleme

  /// Bekleyen notları gönderir, sonra güncel işleri alır. Aynı anda tek eşitleme çalışır.
  Future<void> sync() {
    if (_syncing != null) {
      _syncAgain = true;
      return _syncing!;
    }
    return _syncing = _runSync().whenComplete(() => _syncing = null);
  }

  Future<void> _runSync() async {
    do {
      _syncAgain = false;
      final api = _api;
      if (user == null) return;
      try {
        await _sendPending(api);
        final results = await Future.wait([api.get('/work-orders'), api.get('/machines')]);
        if (!_isCurrent(api)) continue;
        final known = {for (final order in orders) order.id};
        final hadData = updatedAt != null;
        final now = DateTime.now();
        _apply(results[0], results[1], now);
        online = true;
        await _store.write('cache|$_owner', {'orders': results[0], 'machines': results[1], 'at': now.toIso8601String()});
        final fresh = openOrders.where((order) => !known.contains(order.id));
        if (hadData && fresh.isNotEmpty) _messages.add('Yeni iş: ${fresh.first.machineName}');
      } on ApiError catch (error) {
        if (!_isCurrent(api)) continue;
        online = false;
        if (error.status == 401) {
          final waiting = pending.isEmpty ? '' : ' Yazdığın notlar duruyor, girince gönderilecek.';
          await logout('Oturum süren doldu.$waiting');
        }
      }
      if (!_disposed) notifyListeners();
    } while (_syncAgain && !_disposed);
  }

  bool _isCurrent(Api api) => !_disposed && user != null && identical(api, _api);

  void _apply(List<dynamic> orderData, List<dynamic> machineData, DateTime at) {
    orders = [for (final item in orderData) WorkOrder.fromJson(item)];
    machines = {for (final item in machineData) item['id'] as int: Machine.fromJson(item, at)};
    updatedAt = at;
  }

  Future<void> _sendPending(Api api) async {
    for (final note in pending.values.where((note) => note.problem == null).toList()) {
      try {
        final Json saved = await api.post('/work-orders/${note.orderId}/complete', {'note': note.note});
        if (!_isCurrent(api)) return;
        pending.remove(note.orderId);
        // Liste yenilenemese bile iş yeniden açık görünmemeli.
        orders = [for (final order in orders) order.id == note.orderId ? WorkOrder.fromJson(saved) : order];
        _messages.add('${saved['machine_name']}: bakım kaydedildi.');
      } on ApiError catch (error) {
        if (!_isCurrent(api)) return;
        if (error.isTemporary || error.status == 401) rethrow;
        pending[note.orderId] = note.rejected(error.message);
      }
      await _savePending();
      notifyListeners();
    }
  }

  Future<void> _savePending() => _store.write('outbox|$_owner', {
    'notes': [for (final note in pending.values) note.toJson()],
  });

  // --- İşler

  Future<void> complete(WorkOrder order, String note) async {
    pending[order.id] = PendingNote(orderId: order.id, note: note.trim(), writtenAt: DateTime.now());
    await _savePending();
    await _store.remove(_draftKey(order.id));
    notifyListeners();
    await sync();
    if (pending[order.id] case final waiting? when waiting.problem == null) {
      _messages.add('Not telefonda saklandı. Bağlantı gelince gönderilecek.');
    }
  }

  Future<void> discard(int orderId) async {
    pending.remove(orderId);
    await _savePending();
    notifyListeners();
  }

  String _draftKey(int orderId) => 'draft|$_owner|$orderId';

  Draft draft(int orderId) {
    final saved = _store.read(_draftKey(orderId));
    return saved == null ? const Draft() : Draft.fromJson(saved);
  }

  Future<void> saveDraft(int orderId, Draft draft) => _store.write(_draftKey(orderId), draft.toJson());

  // --- Canlı yayın

  void _connect() {
    if (!_useLive || user == null || _disposed) return;
    _retry?.cancel();
    unawaited(_live?.cancel());
    _live = _api.live().listen(_onEvent, onDone: _onLiveClosed);
  }

  void _onEvent(Json event) {
    switch (event['type']) {
      case 'ready':
        _failures = 0;
        unawaited(sync());
      case 'alarm' || 'work_order':
        unawaited(sync());
      case 'reading':
        final Json reading = event['reading'];
        final now = DateTime.now();
        machines = machines.map((id, machine) => MapEntry(id, machine.withReading(reading, now)));
        notifyListeners();
    }
  }

  void _onLiveClosed() {
    if (user == null || _disposed) return;
    online = false;
    notifyListeners();
    final seconds = const [2, 4, 8, 15, 30][_failures.clamp(0, 4)];
    _failures++;
    _retry = Timer(Duration(seconds: seconds), () {
      // Süresi dolmuş oturum burada fark edilir; canlı yayın hangi nedenle kapandığını söylemez.
      unawaited(sync());
      _connect();
    });
  }

  /// Telefon cebe konup geri çıkarıldığında beklemeden yeniden bağlanır.
  void resume() {
    if (user == null) return;
    _failures = 0;
    unawaited(sync());
    _connect();
  }

  void _stopLive() {
    _retry?.cancel();
    unawaited(_live?.cancel());
    _live = null;
  }

  @override
  void dispose() {
    _disposed = true;
    _stopLive();
    _tick?.cancel();
    _messages.close();
    super.dispose();
  }
}
