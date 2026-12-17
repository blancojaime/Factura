import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'app_theme.dart';
import 'features/home/home_screen.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const ProviderScope(child: SpecAfApp()));
}

class SpecAfApp extends StatelessWidget {
  const SpecAfApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'SPEC-AF Inventario',
      debugShowCheckedModeBanner: false,
      theme: temaSpecAf(),
      home: const HomeScreen(),
    );
  }
}
