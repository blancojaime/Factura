import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/providers/providers.dart';
import '../../core/utils/codificacion.dart';
import '../../core/widgets/comunes.dart';

class ConfigScreen extends ConsumerStatefulWidget {
  const ConfigScreen({super.key});
  @override
  ConsumerState<ConfigScreen> createState() => _ConfigScreenState();
}

class _ConfigScreenState extends ConsumerState<ConfigScreen> {
  ConfigCodificacion? _cfg;

  @override
  Widget build(BuildContext context) {
    final async = ref.watch(configProvider);
    return Scaffold(
      appBar: AppBar(title: const Text('Configuración de codificación')),
      body: async.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (e, _) => Center(child: Text('$e')),
        data: (guardada) {
          final c = _cfg ?? guardada;
          final err = c.validar();
          return ListView(padding: const EdgeInsets.all(16), children: [
            Text('Estructura del código: EDIF + AMB + CTA + AUX + CORRELATIVO',
                style: Theme.of(context).textTheme.titleSmall),
            const SizedBox(height: 12),
            _fila('Edificio', c.lenEdif, (v) => setState(() => _cfg = c.copyWith(lenEdif: v))),
            _fila('Ambiente', c.lenAmb, (v) => setState(() => _cfg = c.copyWith(lenAmb: v))),
            _fila('Cuenta', c.lenCta, (v) => setState(() => _cfg = c.copyWith(lenCta: v))),
            _fila('Auxiliar', c.lenAux, (v) => setState(() => _cfg = c.copyWith(lenAux: v))),
            _fila('Correlativo', c.lenCorr, (v) => setState(() => _cfg = c.copyWith(lenCorr: v))),
            const Divider(),
            Text('Total: ${c.total} / $kMaxCodigoAf dígitos',
                style: Theme.of(context).textTheme.titleMedium?.copyWith(
                    color: err == null ? null : Theme.of(context).colorScheme.error)),
            if (err != null) Text(err, style: TextStyle(color: Theme.of(context).colorScheme.error)),
            const SizedBox(height: 8),
            Text('Ejemplo: ${_ejemplo(c)}', style: const TextStyle(fontFamily: 'monospace', fontSize: 16)),
            const SizedBox(height: 8),
            const Text(
              'Aviso: cambiar las longitudes no modifica los códigos ya generados. '
              'Configure esto antes de iniciar el inventario.',
            ),
            const SizedBox(height: 16),
            FilledButton.icon(
              onPressed: err != null
                  ? null
                  : () async {
                      try {
                        await ref.read(repositoryProvider).setConfig(c);
                        ref.refrescar();
                        if (context.mounted) aviso(context, 'Configuración guardada');
                      } catch (e) {
                        if (context.mounted) aviso(context, mensajeError(e), error: true);
                      }
                    },
              icon: const Icon(Icons.save),
              label: const Text('Guardar'),
            ),
          ]);
        },
      ),
    );
  }

  String _ejemplo(ConfigCodificacion c) {
    if (c.validar() != null) return '—';
    return '1'.padLeft(c.lenEdif, '0') + '1'.padLeft(c.lenAmb, '0') + '1'.padLeft(c.lenCta, '0') +
        '1'.padLeft(c.lenAux, '0') + '1'.padLeft(c.lenCorr, '0');
  }

  Widget _fila(String t, int v, ValueChanged<int> onChanged) => Row(children: [
        Expanded(child: Text(t)),
        IconButton(onPressed: v > 1 ? () => onChanged(v - 1) : null, icon: const Icon(Icons.remove_circle_outline)),
        SizedBox(width: 28, child: Text('$v', textAlign: TextAlign.center)),
        IconButton(onPressed: v < 9 ? () => onChanged(v + 1) : null, icon: const Icon(Icons.add_circle_outline)),
      ]);
}
