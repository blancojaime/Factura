import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:intl/intl.dart';

import '../../core/providers/providers.dart';
import '../activos/activos_screen.dart';
import '../activos/codificar_screen.dart';
import '../etiquetas/etiquetas_screen.dart';
import '../paquetes/paquetes_screen.dart';
import '../reportes/reportes_screen.dart';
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
          childAspectRatio: 1.35,
          children: [
            _tile(context, Icons.apartment, '1 · Edificios y ambientes', () => ir(const EdificiosScreen())),
            _tile(context, Icons.account_tree, '2 · Catálogo contable', () => ir(const CatalogoScreen())),
            _tile(context, Icons.qr_code_2, '3 · Codificar ambiente', () => ir(const CodificarScreen())),
            _tile(context, Icons.print, '4 · Etiquetas (stickers)', () => ir(const EtiquetasScreen())),
            _tile(context, Icons.inventory_2, '5 · Fichas de activos', () => ir(const ActivosScreen())),
            _tile(context, Icons.assessment, '6 · Reportes y actas', () => ir(const ReportesScreen())),
            _tile(context, Icons.merge_type, '7 · Paquetes y consolidación', () => ir(const PaquetesScreen())),
            _tile(context, Icons.backup, 'Exportar y respaldo', () => ir(const ExportarScreen())),
            _tile(context, Icons.settings, 'Configuración', () => ir(const ConfigScreen())),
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
