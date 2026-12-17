import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:qr_flutter/qr_flutter.dart';

import '../../core/db/repository.dart';
import '../../core/providers/providers.dart';
import '../../core/utils/foto_service.dart';
import '../../core/widgets/comunes.dart';
import '../etiquetas/etiquetas_screen.dart';
import 'activo_form.dart';

class ActivoDetalleScreen extends ConsumerWidget {
  const ActivoDetalleScreen({super.key, required this.idActivo});
  final int idActivo;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final async = ref.watch(activoProvider(idActivo));
    return async.when(
      loading: () => Scaffold(appBar: AppBar(), body: const Center(child: CircularProgressIndicator())),
      error: (e, _) => Scaffold(appBar: AppBar(), body: Center(child: Text('$e'))),
      data: (a) {
        if (a == null) return Scaffold(appBar: AppBar(), body: const Center(child: Text('Activo no encontrado')));
        return Scaffold(
          appBar: AppBar(
            title: const Text('Ficha del activo'),
            actions: [
              IconButton(icon: const Icon(Icons.edit), tooltip: 'Editar', onPressed: () => Navigator.push(context, MaterialPageRoute<void>(builder: (_) => ActivoForm(activo: a)))),
              IconButton(icon: const Icon(Icons.qr_code_2), tooltip: 'Imprimir sticker', onPressed: () => Navigator.push(context, MaterialPageRoute<void>(builder: (_) => EtiquetasScreen(idEdificio: a['id_edificio'] as int, idAmbiente: a['id_ambiente'] as int, idsPreseleccionados: [idActivo])))),
              IconButton(icon: const Icon(Icons.copy_all), tooltip: 'Duplicar en lote', onPressed: () => _duplicar(context, ref, a)),
              IconButton(icon: const Icon(Icons.delete_outline), tooltip: 'Eliminar', onPressed: () => _eliminar(context, ref, a)),
            ],
          ),
          body: ListView(padding: const EdgeInsets.all(16), children: [
            Center(
              child: Column(children: [
                Container(
                  color: Colors.white,
                  padding: const EdgeInsets.all(8),
                  child: QrImageView(data: a['codigo_fmt'].toString(), size: 180),
                ),
                const SizedBox(height: 8),
                Text(a['codigo_fmt'].toString(), style: const TextStyle(fontFamily: 'monospace', fontSize: 20, fontWeight: FontWeight.bold, letterSpacing: 2)),
              ]),
            ),
            const SizedBox(height: 16),
            _fotos(a),
            const SizedBox(height: 8),
            _f('Descripción', a['descripcion']),
            _f('Edificio', '${a['cod_edif']} · ${a['des_edificio']}'),
            _f('Ambiente', '${a['cod_amb']} · ${a['des_ambiente']}'),
            _f('Cuenta', '${a['cod_cta']} · ${a['descripcion_cuenta']}'),
            _f('Auxiliar', '${a['cod_aux']} · ${a['des_auxiliar']}'),
            _f('Correlativo', a['correlativo']),
            _f('Código anterior', a['codigo_ant']),
            _f('Cantidad', a['cantidad']),
            _f('Estado', a['estado']),
            _f('Material', a['material']),
            _f('Color', a['color']),
            _f('Marca', a['marca']),
            _f('Serie', a['serie']),
            _f('Dimensiones (A×An×L m)', [a['alto'], a['ancho'], a['largo']].every((e) => e == null) ? null : '${a['alto'] ?? '-'} × ${a['ancho'] ?? '-'} × ${a['largo'] ?? '-'}'),
            _f('Costo unitario', a['costo_unit']),
            _f('Donación', a['donacion'] == 1 ? 'Sí' : 'No'),
            _f('Responsable', a['des_responsable']),
            _f('Cargo', a['cargo_responsable']),
            _f('Observación', a['observacion']),
            _f('Registrado', a['fecha_registro']),
            _f('Inventariador', a['inventariador']),
            _f('Etiqueta impresa', a['sticker_impreso'] == 1 ? 'Sí' : 'No'),
            _f('Ficha', a['ficha_completa'] == 1 ? 'Completa' : 'PENDIENTE de completar'),
          ]),
        );
      },
    );
  }

  Widget _fotos(Fila a) {
    final rutas = ['foto_1', 'foto_2', 'foto_3', 'foto_serie'].map((k) => a[k] as String?).whereType<String>().toList();
    if (rutas.isEmpty) return const SizedBox.shrink();
    return SizedBox(
      height: 110,
      child: ListView.separated(
        scrollDirection: Axis.horizontal,
        itemCount: rutas.length,
        separatorBuilder: (_, __) => const SizedBox(width: 8),
        itemBuilder: (_, i) => ClipRRect(borderRadius: BorderRadius.circular(8), child: AspectRatio(aspectRatio: 1, child: MiniaturaFoto(ruta: rutas[i]))),
      ),
    );
  }

  Widget _f(String k, Object? v) {
    if (v == null || v.toString().isEmpty) return const SizedBox.shrink();
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        SizedBox(width: 130, child: Text(k, style: const TextStyle(fontWeight: FontWeight.w600))),
        Expanded(child: Text(v.toString())),
      ]),
    );
  }

  Future<void> _duplicar(BuildContext context, WidgetRef ref, Fila a) async {
    var n = 1;
    final ok = await showDialog<bool>(
      context: context,
      builder: (d) => StatefulBuilder(
        builder: (d, setS) => AlertDialog(
          title: const Text('Duplicar en lote'),
          content: Column(mainAxisSize: MainAxisSize.min, children: [
            const Text('Se crearán copias con la misma ficha y fotos (sin serie ni código anterior), con correlativos consecutivos.'),
            const SizedBox(height: 12),
            Row(mainAxisAlignment: MainAxisAlignment.center, children: [
              IconButton(onPressed: n > 1 ? () => setS(() => n--) : null, icon: const Icon(Icons.remove_circle_outline)),
              Text('$n', style: Theme.of(d).textTheme.headlineSmall),
              IconButton(onPressed: n < 200 ? () => setS(() => n++) : null, icon: const Icon(Icons.add_circle_outline)),
            ]),
          ]),
          actions: [
            TextButton(onPressed: () => Navigator.pop(d, false), child: const Text('Cancelar')),
            FilledButton(onPressed: () => Navigator.pop(d, true), child: const Text('Duplicar')),
          ],
        ),
      ),
    );
    if (ok != true) return;
    try {
      final datos = Map<String, Object?>.from(a)..['serie'] = null..['codigo_ant'] = null..['sticker_impreso'] = 0;
      final cods = await ref.read(repositoryProvider).crearActivos(datos, copias: n);
      ref.refrescar();
      if (context.mounted) aviso(context, cods.length == 1 ? 'Creado: ${cods.first}' : 'Creados ${cods.length}: ${cods.first} … ${cods.last}');
    } catch (e) {
      if (context.mounted) aviso(context, mensajeError(e), error: true);
    }
  }

  Future<void> _eliminar(BuildContext context, WidgetRef ref, Fila a) async {
    if (!await confirmar(context, 'Eliminar activo', '¿Eliminar ${a['codigo_af']}? El correlativo quedará libre solo si es el último.')) return;
    try {
      final huerfanas = await ref.read(repositoryProvider).eliminarActivo(idActivo);
      for (final r in huerfanas) {
        await FotoService.borrar(r);
      }
      ref.refrescar();
      if (context.mounted) Navigator.pop(context);
    } catch (e) {
      if (context.mounted) aviso(context, mensajeError(e), error: true);
    }
  }
}
