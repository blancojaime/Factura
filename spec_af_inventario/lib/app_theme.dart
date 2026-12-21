import 'package:flutter/material.dart';

/// Paleta JB-Activos (tomada del logo): azules corporativos + acentos vivos para cada módulo.
const kAzul = Color(0xFF2F6DB5);
const kAzulOscuro = Color(0xFF1B4F8F);
const kAzulClaro = Color(0xFF5BA3E0);

/// Se mantiene por compatibilidad con las pruebas: la interfaz ya no tiene animaciones continuas.
bool kAnimacionesContinuas = false;

ThemeData temaJb() {
  final cs = ColorScheme.fromSeed(seedColor: kAzul, brightness: Brightness.light).copyWith(
    primary: kAzul,
    secondary: const Color(0xFF00A99D),
    tertiary: const Color(0xFFF59E0B),
  );
  return ThemeData(
    colorScheme: cs,
    useMaterial3: true,
    // Interfaz estática: sin efectos de ondas ni transiciones animadas entre pantallas.
    splashFactory: NoSplash.splashFactory,
    pageTransitionsTheme: const PageTransitionsTheme(builders: {
      TargetPlatform.android: _SinTransicion(),
      TargetPlatform.iOS: _SinTransicion(),
      TargetPlatform.linux: _SinTransicion(),
      TargetPlatform.windows: _SinTransicion(),
      TargetPlatform.macOS: _SinTransicion(),
    }),
    scaffoldBackgroundColor: const Color(0xFFF3F7FB),
    appBarTheme: const AppBarTheme(
      backgroundColor: kAzulOscuro,
      foregroundColor: Colors.white,
      elevation: 0,
      centerTitle: false,
      iconTheme: IconThemeData(color: Colors.white),
      actionsIconTheme: IconThemeData(color: Colors.white),
    ),
    tabBarTheme: const TabBarThemeData(
      labelColor: Colors.white,
      unselectedLabelColor: Color(0xFFBBD5F0),
      indicatorColor: Color(0xFFFFC857),
    ),
    cardTheme: CardThemeData(
      elevation: 1.5,
      shadowColor: kAzul.withValues(alpha: 0.25),
      surfaceTintColor: Colors.white,
      color: Colors.white,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
    ),
    inputDecorationTheme: InputDecorationTheme(
      border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
      isDense: true,
      filled: true,
      fillColor: Colors.white,
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        backgroundColor: kAzul,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
      ),
    ),
    floatingActionButtonTheme: const FloatingActionButtonThemeData(backgroundColor: Color(0xFF00A99D), foregroundColor: Colors.white),
    listTileTheme: const ListTileThemeData(iconColor: kAzul),
    chipTheme: ChipThemeData(selectedColor: kAzulClaro.withValues(alpha: 0.35)),
  );
}

class _SinTransicion extends PageTransitionsBuilder {
  const _SinTransicion();
  @override
  Widget buildTransitions<T>(PageRoute<T> route, BuildContext context, Animation<double> animation, Animation<double> secondaryAnimation, Widget child) => child;
}
