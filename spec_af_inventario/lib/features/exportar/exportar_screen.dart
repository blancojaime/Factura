import 'dart:io';

import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:share_plus/share_plus.dart';

import '../../core/providers/providers.dart';
import '../../core/utils/backup_service.dart';
import '../../core/widgets/comunes.dart';

class ExportarScreen extends ConsumerStatefulWidget {
  const ExportarScreen({super.key});
  @override
  ConsumerState<ExportarScreen> createState() => _ExportarScreenState();
}

class _ExportarScreenState extends ConsumerState<ExportarScreen> {
  bool _ocupado = false;

  Future<void> _ejecutar(Future<File> Function() generar, String texto) async {
    setState(() => _ocupado = true);
    try {
      final f = await generar();
      await Share.shareXFiles([XFile(f.path)], text: texto);
    } catch (e) {
      if (mounted) aviso(context, mensajeError(e), error: true);
    } finally {
      if (mounted) setState(() => _ocupado = false);
    }
  }

  Future<void> _restaurar() async {
    if (!await confirmar(context, 'Restaurar respaldo', 'Se reemplazarán TODOS los datos y fotos actuales por los del respaldo. ¿Continuar?', ok: 'Restaurar')) return;
    try {
      final r = await FilePicker.platform.pickFiles(type: FileType.custom, allowedExtensions: ['zip'], withData: true);
      final bytes = r?.files.single.bytes;
      if (bytes == null) return;
      setState(() => _ocupado = true);
      await BackupService.restaurar(bytes);
      ref.refrescar();
      if (mounted) aviso(context, 'Respaldo restaurado correctamente.');
    } catch (e) {
      if (mounted) aviso(context, 'No se pudo restaurar: ${mensajeError(e)}', error: true);
    } finally {
      if (mounted) setState(() => _ocupado = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final svc = ref.read(paqueteServiceProvider);
    return Scaffold(
      appBar: AppBar(title: const Text('Exportar y respaldo')),
      body: Stack(children: [
        ListView(padding: const EdgeInsets.all(16), children: [
          _card(Icons.table_view, 'Exportar a Excel (.xlsx)', 'Hojas: AUXILIAR (activos), EDIFICIOS, AMBIENTES, CUENTAS y AUX_CTA.', 'Exportar Excel', () => _ejecutar(svc.exportarExcel, 'Inventario JB-Activos')),
          _card(Icons.folder_zip, 'Exportar Excel + fotos (.zip)', 'Paquete con el Excel y la carpeta fotos/ para enviar por WhatsApp, Bluetooth, cable o correo.', 'Exportar ZIP', () => _ejecutar(() => svc.exportarZip(), 'Inventario JB-Activos con fotos')),
          const Divider(height: 32),
          _card(Icons.backup, 'Respaldo local completo', 'Base de datos + fotos. Guárdelo en otro dispositivo o en la nube cuando tenga conexión.', 'Crear respaldo', () => _ejecutar(BackupService.crear, 'Respaldo JB-Activos')),
          _card(Icons.restore, 'Restaurar respaldo', 'Reemplaza los datos actuales con un respaldo (.zip) creado por esta aplicación.', 'Restaurar…', _restaurar),
        ]),
        if (_ocupado) const ColoredBox(color: Color(0x66000000), child: Center(child: CircularProgressIndicator())),
      ]),
    );
  }

  Widget _card(IconData i, String t, String d, String b, VoidCallback f) => Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [Icon(i), const SizedBox(width: 12), Expanded(child: Text(t, style: Theme.of(context).textTheme.titleMedium))]),
            const SizedBox(height: 8),
            Text(d),
            const SizedBox(height: 12),
            Align(alignment: Alignment.centerRight, child: FilledButton(onPressed: _ocupado ? null : f, child: Text(b))),
          ]),
        ),
      );
}
