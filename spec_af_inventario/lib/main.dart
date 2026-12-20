import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'app_theme.dart';
import 'features/inicio/puerta_inicio.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const ProviderScope(child: JbApp()));
}

class JbApp extends StatelessWidget {
  const JbApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'JB-Activos',
      debugShowCheckedModeBanner: false,
      theme: temaJb(),
      home: const PuertaInicio(),
    );
  }
}
