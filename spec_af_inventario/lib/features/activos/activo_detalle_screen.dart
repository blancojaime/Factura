import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:qr_flutter/qr_flutter.dart';

import '../../core/db/repository.dart';
import '../../core/providers/providers.dart';
import '../../core/utils/foto_service.dart';
import '../../core/widgets/comunes.dart';
import '../../core/models/ficha_tecnica.dart';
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
              IconButton(icon: const Icon(Icons.picture_as_pdf), tooltip: 'Reporte individual (PDF)', onPressed: () => _pdf(context, ref)),
              if (a['anulado'] != 1) IconButton(icon: const Icon(Icons.edit), tooltip: 'Editar', onPressed: () => Navigator.push(context, MaterialPageRoute<void>(builder: (_) => ActivoForm(activo: a)))),
              if (a['anulado'] != 1) IconButton(icon: const Icon(Icons.qr_code_2), tooltip: 'Imprimir sticker', onPressed: () => Navigator.push(context, MaterialPageRoute<void>(builder: (_) => EtiquetasScreen(idEdificio: a['id_edificio'] as int, idAmbiente: a['id_ambiente'] as int, idsPreseleccionados: [idActivo])))),
              if (a['anulado'] != 1) IconButton(icon: const Icon(Icons.copy_all), tooltip: 'Duplicar en lote', onPressed: () => _duplicar(context, ref, a)),
              if (a['anulado'] != 1)
                IconButton(
                  icon: Icon(a['sticker_impreso'] == 1 ? Icons.block : Icons.delete_outline),
                  tooltip: a['sticker_impreso'] == 1 ? 'Anular código (sticker ya impreso)' : 'Eliminar',
                  onPressed: () => a['sticker_impreso'] == 1 ? _anular(context, ref, a) : _eliminar(context, ref, a),
                ),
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
            if (a['anulado'] == 1)
              Card(
                color: const Color(0xFFFFEBEE),
                child: ListTile(
                  leading: const Icon(Icons.block, color: Colors.red),
                  title: const Text('CÓDIGO ANULADO', style: TextStyle(color: Colors.red, fontWeight: FontWeight.bold)),
                  subtitle: Text('${a['motivo_anulacion'] ?? ''}\n${(a['fecha_anulacion'] ?? '').toString().split('T').first} · ${a['anulado_por'] ?? ''}'),
                  isThreeLine: true,
                ),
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
            ..._tecnica(a),
          ]),
        );
      },
    );
  }

  List<Widget> _tecnica(Fila a) {
    final tf = a['tipo_ficha'] as String?;
    final campos = camposDe(tf);
    if (campos.isEmpty) return const [];
    final v = decodificarDatosTec(a['datos_tec'] as String?);
    String? sec;
    final out = <Widget>[const Divider(height: 28), Text(tf == kFichaVehiculo ? 'FICHA TÉCNICA · REVALÚO DEL VEHÍCULO' : 'FICHA TÉCNICA · AVALÚO DEL INMUEBLE', style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 15))];
    for (final c in campos) {
      if ((v[c.clave] ?? '').isEmpty) continue;
      if (c.seccion != sec) {
        sec = c.seccion;
        out.add(Padding(padding: const EdgeInsets.only(top: 10), child: Text(c.seccion, style: const TextStyle(color: Colors.blueGrey, fontWeight: FontWeight.w600))));
      }
      out.add(_f(c.etiqueta, c.unidad == null ? v[c.clave] : '${v[c.clave]} ${c.unidad}'));
    }
    return out;
  }

  Future<void> _pdf(BuildContext context, WidgetRef ref) async {
    try {
      final f = await ref.read(reportesServiceProvider).fichaActivoPdf(idActivo);
      await compartirArchivo(f, texto: 'Ficha del activo');
    } catch (e) {
      if (context.mounted) aviso(context, mensajeError(e), error: true);
    }
  }

  Future<void> _anular(BuildContext context, WidgetRef ref, Fila a) async {
    var motivo = kMotivosAnulacion.first;
    var reponer = true;
    final otro = TextEditingController();
    final ok = await showDialog<bool>(
      context: context,
      builder: (d) => StatefulBuilder(
        builder: (d, set) => AlertDialog(
          title: const Text('Anular código'),
          content: SingleChildScrollView(
            child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text('El sticker de ${a['codigo_fmt']} ya fue impreso: no se borra, se marca ANULADO y su correlativo queda reservado (no se reutiliza). Figurará en el reporte de anulados.'),
              const SizedBox(height: 10),
              DropdownButtonFormField<String>(
                value: motivo,
                isExpanded: true,
                decoration: const InputDecoration(labelText: 'Motivo'),
                items: [for (final m in kMotivosAnulacion) DropdownMenuItem(value: m, child: Text(m))],
                onChanged: (v) => set(() => motivo = v!),
              ),
              if (motivo == 'Otro') TextField(controller: otro, decoration: const InputDecoration(labelText: 'Detalle del motivo')),
              SwitchListTile(contentPadding: EdgeInsets.zero, title: const Text('Crear un código de reemplazo'), subtitle: const Text('Copia la ficha con el siguiente correlativo'), value: reponer, onChanged: (v) => set(() => reponer = v)),
            ]),
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(d, false), child: const Text('Cancelar')),
            FilledButton(style: FilledButton.styleFrom(backgroundColor: Colors.red), onPressed: () => Navigator.pop(d, true), child: const Text('Anular')),
          ],
        ),
      ),
    );
    if (ok != true) return;
    try {
      final texto = motivo == 'Otro' && otro.text.trim().isNotEmpty ? 'Otro: ${otro.text.trim()}' : motivo;
      final nuevo = await ref.read(repositoryProvider).anularActivo(idActivo, texto, usuario: ref.read(sesionProvider)?.usuario ?? '', reponer: reponer);
      ref.refrescar();
      if (context.mounted) aviso(context, nuevo == null ? 'Código anulado.' : 'Código anulado. Reemplazo: $nuevo');
    } catch (e) {
      if (context.mounted) aviso(context, mensajeError(e), error: true);
    }
  }

  Widget _fotos(Fila a) {
    final rutas = ['foto_1', 'foto_2', 'foto_3', 'foto_4', 'foto_serie'].map((k) => a[k] as String?).whereType<String>().toList();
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
    if (!await confirmar(context, 'Eliminar activo', '¿Eliminar ${a['codigo_fmt']}? Como el sticker aún no se imprimió, los correlativos de los demás activos del grupo se renumerarán para quedar consecutivos.')) return;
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
