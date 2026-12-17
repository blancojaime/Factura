import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:intl/intl.dart';

import '../../core/providers/providers.dart';
import '../activos/activos_screen.dart';
import '../catalogo/catalogo_screen.dart';
import '../config/config_screen.dart';
import '../edificios/edificios_screen.dart';
import '../exportar/exportar_screen.dart';

class HomeScreen extends ConsumerWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final stats = ref.watch(statsProvider);
    void ir(Widget w) => Navigator.push(context, MaterialPageRoute<void>(builder: (_) => w));
    final moneda = NumberFormat('#,##0.00', 'es');

    return Scaffold(
      appBar: AppBar(title: const Text('SPEC-AF Inventario')),
      body: ListView(padding: const EdgeInsets.all(16), children: [
        stats.when(
          loading: () => const LinearProgressIndicator(),
          error: (e, _) => Text('Error: $e'),
          data: (s) => Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Wrap(spacing: 24, runSpacing: 12, children: [
                _dato(context, '${s['activos']}', 'Activos'),
                _dato(context, '${s['edificios']}', 'Edificios'),
                _dato(context, '${s['ambientes']}', 'Ambientes'),
                _dato(context, '${s['cuentas']}', 'Cuentas'),
                _dato(context, moneda.format((s['valor'] as num).toDouble()), 'Valor total'),
              ]),
            ),
          ),
        ),
        const SizedBox(height: 12),
        GridView.count(
          crossAxisCount: 2,
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          mainAxisSpacing: 12,
          crossAxisSpacing: 12,
          childAspectRatio: 1.3,
          children: [
            _tile(context, Icons.inventory_2, 'Activos fijos', () => ir(const ActivosScreen())),
            _tile(context, Icons.apartment, 'Edificios y ambientes', () => ir(const EdificiosScreen())),
            _tile(context, Icons.account_tree, 'Catálogo contable', () => ir(const CatalogoScreen())),
            _tile(context, Icons.table_view, 'Exportar / Respaldo', () => ir(const ExportarScreen())),
            _tile(context, Icons.settings, 'Codificación', () => ir(const ConfigScreen())),
          ],
        ),
        const SizedBox(height: 16),
        Text('Funciona 100% sin conexión. Los datos se guardan en este dispositivo.',
            textAlign: TextAlign.center, style: Theme.of(context).textTheme.bodySmall),
      ]),
    );
  }

  Widget _dato(BuildContext c, String valor, String etiqueta) => Column(children: [
        Text(valor, style: Theme.of(c).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.bold)),
        Text(etiqueta, style: Theme.of(c).textTheme.labelMedium),
      ]);

  Widget _tile(BuildContext c, IconData i, String t, VoidCallback f) => Card(
        child: InkWell(
          onTap: f,
          child: Column(mainAxisAlignment: MainAxisAlignment.center, children: [
            Icon(i, size: 40, color: Theme.of(c).colorScheme.primary),
            const SizedBox(height: 8),
            Text(t, textAlign: TextAlign.center),
          ]),
        ),
      );
}
