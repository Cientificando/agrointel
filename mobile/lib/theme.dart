import 'package:flutter/material.dart';

/// Tokens do AG-08 §5–6 (iguais a `brand/tokens.json`).
abstract final class AiColors {
  static const terraNoite = Color(0xFF0B1D2E);
  static const terra700 = Color(0xFF16324A);
  static const broto = Color(0xFF2E9D5B);
  static const brotoClaro = Color(0xFF8FD3A8);
  static const colheita = Color(0xFFE0A43A);
  static const ardosia = Color(0xFF5E7A92);
  static const tinta = Color(0xFF0E1116);
  static const cinza600 = Color(0xFF4A5563);
  static const cinza200 = Color(0xFFD5DAE0);
  static const nevoa = Color(0xFFEEF2F5);
  static const papel = Color(0xFFF8FAFB);
  static const alerta = Color(0xFFC8443A);
}

/// Raios (AG-06 §4): 6 campos · 10 botões e cartões · 14 folhas.
ThemeData buildTheme() {
  const scheme = ColorScheme.light(
    primary: AiColors.broto,
    onPrimary: Colors.white,
    secondary: AiColors.terraNoite,
    onSecondary: Colors.white,
    tertiary: AiColors.colheita,
    error: AiColors.alerta,
    surface: Colors.white,
    onSurface: AiColors.tinta,
  );
  final rounded10 = RoundedRectangleBorder(borderRadius: BorderRadius.circular(10));
  return ThemeData(
    useMaterial3: true,
    colorScheme: scheme,
    fontFamily: 'Inter',
    scaffoldBackgroundColor: AiColors.papel,
    appBarTheme: const AppBarTheme(backgroundColor: AiColors.terraNoite, foregroundColor: Colors.white),
    cardTheme: CardThemeData(
      color: Colors.white,
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(10),
        side: const BorderSide(color: AiColors.cinza200),
      ),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(minimumSize: const Size(48, 48), shape: rounded10),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        minimumSize: const Size(48, 48),
        shape: rounded10,
        foregroundColor: AiColors.terraNoite,
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: Colors.white,
      border: OutlineInputBorder(borderRadius: BorderRadius.circular(6)),
    ),
    navigationBarTheme: const NavigationBarThemeData(
      backgroundColor: Colors.white,
      indicatorColor: AiColors.nevoa,
      labelBehavior: NavigationDestinationLabelBehavior.alwaysShow,
    ),
    bottomSheetTheme: const BottomSheetThemeData(
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(14))),
    ),
  );
}
