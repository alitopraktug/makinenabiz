import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:makinenabiz/main.dart';
import 'package:makinenabiz/session.dart';
import 'package:makinenabiz/store.dart';
import 'package:material_ui/material_ui.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'fake_server.dart';

void main() {
  // Küçük telefon ve büyütülmüş yazı; taşma olursa test kendiliğinden düşer.
  for (final scale in [1.0, 1.6]) {
    testWidgets('giriş, kontrol, not ve bakım tamamlama (yazı x$scale)', (tester) async {
      tester.view
        ..physicalSize = const Size(360, 640)
        ..devicePixelRatio = 1;
      tester.platformDispatcher.textScaleFactorTestValue = scale;
      addTearDown(tester.view.reset);
      addTearDown(tester.platformDispatcher.clearAllTestValues);
      SharedPreferences.setMockInitialValues({});
      FlutterSecureStorage.setMockInitialValues({});
      final server = FakeServer();
      final session = Session(await Store.open(), client: server.client, useLive: false);

      Future<void> press(Finder finder) async {
        await tester.ensureVisible(finder);
        await tester.pumpAndSettle();
        await tester.tap(finder);
        await tester.pumpAndSettle();
      }

      await tester.pumpWidget(MakineNabiz(session: session));
      await tester.enterText(find.byType(TextField).first, 'a@b.test');
      await tester.enterText(find.byType(TextField).last, 'sifre');
      await press(find.text('Giriş yap'));
      await tester.pumpAndSettle();
      expect(find.text('2 iş seni bekliyor'), findsOneWidget);

      await press(find.text('İşe bak'));
      await tester.pumpAndSettle();
      expect(find.text('Makine normalinden sıcak'), findsOneWidget);
      expect(tester.widget<FilledButton>(find.byType(FilledButton).last).onPressed, isNull);

      await press(find.byType(Checkbox).first);
      await press(find.text('Soğutma temizlendi'));
      await tester.pumpAndSettle();

      // Yarım kalan iş geri dönünce olduğu gibi durur.
      await tester.tap(find.byType(BackButton));
      await tester.pumpAndSettle();
      await press(find.text('İşe bak'));
      await tester.pumpAndSettle();
      expect(tester.widget<Checkbox>(find.byType(Checkbox).first).value, isTrue);

      server.offline = true;
      await tester.tap(find.text('Bakımı tamamla'));
      await tester.pumpAndSettle();
      expect(find.text('1 iş seni bekliyor'), findsOneWidget);
      expect(find.textContaining('Bağlantı yok'), findsOneWidget);
      expect(session.pending[2]!.note, 'Soğutma temizlendi');

      server.offline = false;
      await session.sync();
      await tester.pumpAndSettle();
      expect(session.pending, isEmpty);
      expect(find.textContaining('Bağlantı yok'), findsNothing);

      await tester.pumpWidget(const SizedBox());
      session.dispose();
      await tester.pumpAndSettle();
    });
  }
}
