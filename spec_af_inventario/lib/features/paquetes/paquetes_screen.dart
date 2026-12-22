import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/db/fusion.dart';
import '../../core/db/repository.dart';
import '../../core/providers/providers.dart';
import '../../core/widgets/comunes.dart';

/// Trabajo en equipo: el coordinador reparte ambientes (paquete de trabajo), cada inventariador
/// entrega su avance (paquete de resultados) y el coordinador los consolida en una sola base.
class PaquetesScreen extends ConsumerStatefulWidget {
  const PaquetesScreen({super.key});
  @override
  ConsumerState<PaquetesScreen> createState() => _PaquetesScreenState();
}

class _PaquetesScreenState extends ConsumerState<PaquetesScreen> {
  int? _idEdif;
  final Set<int> _ambs = {};
  bool _ocupado = false;

  Future<void> _exportar({required bool resultados}) async {
    if (_idEdif == null || _ambs.isEmpty) {
      aviso(context, 'Elija un edificio y al menos un ambiente.', error: true);
      return;
    }
    setState(() => _ocupado = true);
    try {
      final f = await ref.read(paqueteServiceProvider).exportarZip(
            idEdificio: _idEdif,
            idsAmbientes: _ambs,
            incluirActivos: resultados,
            prefijo: resultados ? 'RESULTADOS' : 'TRABAJO',
          );
      await compartirArchivo(f, texto: resultados ? 'Resultados de inventariación' : 'Paquete de trabajo');
    } catch (e) {
      if (mounted) aviso(context, mensajeError(e), error: true);
    } finally {
      if (mounted) setState(() => _ocupado = false);
    }
  }

  Future<void> _importar({bool continuidad = false}) async {
    try {
      final r = await FilePicker.platform.pickFiles(type: FileType.custom, allowedExtensions: ['zip', 'xlsx'], allowMultiple: true, withData: true);
      if (r == null || r.files.isEmpty) return;
      setState(() => _ocupado = true);
      final svc = ref.read(paqueteServiceProvider);
      final aplicarConfig = !await svc.hayActivos();
      final total = ResumenFusion();
      final informe = StringBuffer();
      for (final f in r.files) {
        final bytes = f.bytes;
        if (bytes == null) continue;
        try {
          final res = await svc.importar(bytes, f.name, aplicarConfig: aplicarConfig);
          total.sumar(res);
          informe.writeln('✔ ${f.name}');
        } catch (e) {
          informe.writeln('✘ ${f.name}: ${mensajeError(e)}');
        }
      }
      ref.refrescar();
      final nTotal = continuidad ? (await ref.read(repositoryProvider).activos()).length : 0;
      if (!mounted) return;
      await showDialog<void>(
        context: context,
        builder: (d) => AlertDialog(
          title: Text(continuidad ? 'Base de la web cargada' : 'Resultado de la importación'),
          content: SingleChildScrollView(child: Text('${informe.toString().trim()}\n\n${total.texto()}${continuidad ? '\n\nActivos en este teléfono: $nTotal. Las nuevas codificaciones continúan la numeración: cada ambiente y auxiliar sigue con el correlativo siguiente, sin repetir códigos. Marque las compras nuevas como "Nueva adquisición" para llevarlas a la Unidad de Activos Fijos.' : ''}')),
          actions: [TextButton(onPressed: () => Navigator.pop(d), child: const Text('Cerrar'))],
        ),
      );
    } catch (e) {
      if (mounted) aviso(context, 'No se pudo importar: ${mensajeError(e)}', error: true);
    } finally {
      if (mounted) setState(() => _ocupado = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final edificios = ref.watch(edificiosProvider).valueOrNull ?? const <Fila>[];
    final ambientes = _idEdif == null ? const <Fila>[] : (ref.watch(ambientesProvider(_idEdif!)).valueOrNull ?? const <Fila>[]);
    return Scaffold(
      appBar: AppBar(title: const Text('Paquetes y consolidación')),
      body: Stack(children: [
        ListView(padding: const EdgeInsets.all(16), children: [
          Text('1. Elija el edificio y los ambientes', style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: 8),
          DropdownButtonFormField<int>(
            key: ValueKey('e$_idEdif'),
            initialValue: _idEdif,
            isExpanded: true,
            decoration: const InputDecoration(labelText: 'Edificio'),
            items: [for (final e in edificios) DropdownMenuItem(value: e['id_edificio'] as int, child: Text('${e['cod_edif']} · ${e['descripcion']}', overflow: TextOverflow.ellipsis))],
            onChanged: (v) => setState(() {
              _idEdif = v;
              _ambs.clear();
            }),
          ),
          if (_idEdif != null) ...[
            Row(children: [
              TextButton(onPressed: () => setState(() => _ambs.addAll(ambientes.map((m) => m['id_ambiente'] as int))), child: const Text('Todos')),
              TextButton(onPressed: () => setState(_ambs.clear), child: const Text('Ninguno')),
            ]),
            for (final m in ambientes)
              CheckboxListTile(
                dense: true,
                value: _ambs.contains(m['id_ambiente']),
                onChanged: (v) => setState(() => v == true ? _ambs.add(m['id_ambiente'] as int) : _ambs.remove(m['id_ambiente'])),
                title: Text('${m['cod_amb']} · ${m['des_ambiente']}'),
                subtitle: Text('${m['n_activos']} activos'),
              ),
          ],
          const Divider(height: 32),
          _card('Preparar paquete de trabajo', 'Coordinador: edificio, ambientes elegidos, catálogo contable, entidad, logos y codificación, SIN activos. Cada inventariador lo instala para partir con los mismos códigos.', Icons.outbox, 'Crear paquete de trabajo', _ocupado ? null : () => _exportar(resultados: false)),
          _card('Entregar mi trabajo', 'Inventariador: ambientes elegidos con todos sus activos y fotos. Envíe el ZIP al coordinador (WhatsApp, Bluetooth, cable, correo).', Icons.upload_file, 'Crear paquete de resultados', _ocupado ? null : () => _exportar(resultados: true)),
          _card('Continuidad tras la consultoría: cargar la base de la web', 'Para quien seguirá solo con la app móvil: seleccione el ZIP completo que exporta la aplicación web al concluir la consultoría (inventario.xlsx + fotos). Se cargan TODOS los activos con sus fotos, el catálogo, los edificios y la codificación, y los códigos nuevos continúan la numeración.', Icons.cloud_download, 'Cargar base de la web…', _ocupado ? null : () => _importar(continuidad: true)),
          _card('Instalar o consolidar paquetes', 'Seleccione uno o VARIOS .zip/.xlsx. Se fusionan por código: lo nuevo se agrega, lo más reciente actualiza y los choques de código se informan sin sobrescribir nada.', Icons.merge_type, 'Importar paquetes…', _ocupado ? null : _importar),
        ]),
        if (_ocupado) const ColoredBox(color: Color(0x66000000), child: Center(child: CircularProgressIndicator())),
      ]),
    );
  }

  Widget _card(String t, String d, IconData i, String b, VoidCallback? f) => Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [Ic(i), const SizedBox(width: 12), Expanded(child: Text(t, style: Theme.of(context).textTheme.titleMedium))]),
            const SizedBox(height: 8),
            Text(d),
            const SizedBox(height: 12),
            Align(alignment: Alignment.centerRight, child: FilledButton(onPressed: f, child: Text(b))),
          ]),
        ),
      );
}
