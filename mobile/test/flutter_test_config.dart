import 'dart:async';

import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

/// Testlerin varsayılan yazı tipi her harfi kare çizer; taşma kontrolü gerçek yazı tipiyle yapılır.
Future<void> testExecutable(FutureOr<void> Function() testMain) async {
  TestWidgetsFlutterBinding.ensureInitialized();
  final font = FontLoader('Sofia Sans');
  for (final name in ['400Regular', '600SemiBold', '800ExtraBold']) {
    font.addFont(rootBundle.load('assets/fonts/SofiaSans_$name.ttf'));
  }
  await font.load();
  await testMain();
}
