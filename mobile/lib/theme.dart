import 'package:material_ui/material_ui.dart';

/// Web paneliyle aynı renkler: eski takım tezgâhlarının reseda yeşili ve atölye uyarı işaretleri.
abstract final class Reseda {
  static const paint = Color(0xFF3F5D4C);
  static const deep = Color(0xFF2C4437);
  static const text = Color(0xFFD5E0D8);
  static const page = Color(0xFFE8ECE6);
  static const sheet = Color(0xFFFBFCFA);
  static const ink = Color(0xFF18231D);
  static const muted = Color(0xFF55635A);
  static const border = Color(0xFFC6CFC6);
  static const red = Color(0xFFCF3327);
}

ThemeData appTheme() {
  const scheme = ColorScheme.light(
    primary: Reseda.deep,
    onPrimary: Colors.white,
    secondary: Reseda.paint,
    surface: Reseda.sheet,
    onSurface: Reseda.ink,
    onSurfaceVariant: Reseda.muted,
    outline: Color(0xFF8D9B91),
    outlineVariant: Reseda.border,
    error: Reseda.red,
  );
  final shape = RoundedRectangleBorder(borderRadius: BorderRadius.circular(6));
  const label = TextStyle(fontFamily: 'Sofia Sans', fontSize: 19, fontWeight: FontWeight.w600, letterSpacing: 0);
  return ThemeData(
    colorScheme: scheme,
    fontFamily: 'Sofia Sans',
    scaffoldBackgroundColor: Reseda.page,
    textTheme: const TextTheme(
      headlineMedium: TextStyle(fontSize: 32, height: 1.08, fontWeight: FontWeight.w800, letterSpacing: -.3),
      titleLarge: TextStyle(letterSpacing: 0, fontSize: 22, height: 1.2, fontWeight: FontWeight.w800),
      titleMedium: TextStyle(letterSpacing: 0, fontSize: 19, height: 1.25, fontWeight: FontWeight.w600),
      bodyLarge: TextStyle(letterSpacing: 0, fontSize: 18, height: 1.4),
      bodyMedium: TextStyle(letterSpacing: 0, fontSize: 17, height: 1.4),
      bodySmall: TextStyle(letterSpacing: 0, fontSize: 15.5, height: 1.35, color: Reseda.muted),
    ),
    // Eldivenle de basılabilsin diye ana düğmeler 58 piksel yüksek.
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(58), shape: shape, textStyle: label),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        minimumSize: const Size(48, 50),
        padding: const EdgeInsets.symmetric(horizontal: 14),
        foregroundColor: Reseda.ink,
        side: const BorderSide(color: Reseda.paint, width: 1.5),
        shape: shape,
        textStyle: label.copyWith(fontSize: 17),
      ),
    ),
    textButtonTheme: TextButtonThemeData(
      style: TextButton.styleFrom(minimumSize: const Size(48, 48), shape: shape, textStyle: label.copyWith(fontSize: 17)),
    ),
    inputDecorationTheme: const InputDecorationThemeData(
      filled: true,
      fillColor: Colors.white,
      contentPadding: EdgeInsets.symmetric(horizontal: 14, vertical: 17),
      border: OutlineInputBorder(),
    ),
    snackBarTheme: const SnackBarThemeData(
      backgroundColor: Reseda.ink,
      behavior: SnackBarBehavior.floating,
      contentTextStyle: TextStyle(fontFamily: 'Sofia Sans', fontSize: 17, fontWeight: FontWeight.w600, color: Colors.white),
    ),
  );
}
