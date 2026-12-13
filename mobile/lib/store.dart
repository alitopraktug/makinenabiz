import 'dart:convert';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'models.dart';

/// Telefonda kalan her şey. Oturum anahtarı şifreli alanda, diğerleri uygulama ayarlarında durur.
class Store {
  Store._(this._prefs);
  static Future<Store> open() async => Store._(await SharedPreferences.getInstance());

  static const _secure = FlutterSecureStorage();
  final SharedPreferences _prefs;

  String? get server => _prefs.getString('server');
  Future<void> setServer(String value) => _prefs.setString('server', value);

  Future<String?> readToken() async {
    try {
      return await _secure.read(key: 'token');
    } on Exception {
      return null; // Anahtar okunamazsa yeniden giriş istenir.
    }
  }

  Future<void> writeToken(String? value) =>
      value == null ? _secure.delete(key: 'token') : _secure.write(key: 'token', value: value);

  Json? read(String key) {
    final text = _prefs.getString(key);
    return text == null ? null : jsonDecode(text) as Json;
  }

  Future<void> write(String key, Json value) => _prefs.setString(key, jsonEncode(value));
  Future<void> remove(String key) => _prefs.remove(key);
}
