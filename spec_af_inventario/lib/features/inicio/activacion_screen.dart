import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:share_plus/share_plus.dart';

import '../../app_theme.dart';
import '../../core/providers/providers.dart';
import '../../core/seguridad/licencia_service.dart';
import '../../core/utils/backup_service.dart';
import '../../core/widgets/comunes.dart';
import 'login_screen.dart';

/// Muestra el ID del equipo y recibe el código de activación que emite el autor del sistema.
/// Con [bloqueada] (prueba vencida) es la única pantalla disponible, junto con el respaldo de datos.
class ActivacionScreen extends ConsumerStatefulWidget {
  const ActivacionScreen({super.key, required this.info, this.bloqueada = false});
  final InfoLicencia info;
  final bool bloqueada;
  @override
  ConsumerState<ActivacionScreen> createState() => _ActivacionScreenState();
}

class _ActivacionScreenState extends ConsumerState<ActivacionScreen> {
  final _codigo = TextEditingController();
  bool _ocupado = false;

  Future<void> _activar() async {
    setState(() => _ocupado = true);
    try {
      final err = await ref.read(licenciaServiceProvider).activar(_codigo.text);
      if (!mounted) return;
      if (err != null) {
        aviso(context, err, error: true);
      } else {
        ref.refrescar();
        aviso(context, '¡Licencia activada correctamente!');
        if (!widget.bloqueada) Navigator.pop(context);
      }
    } finally {
      if (mounted) setState(() => _ocupado = false);
    }
  }

  Future<void> _pegar() async {
    final d = await Clipboard.getData(Clipboard.kTextPlain);
    if (d?.text != null) setState(() => _codigo.text = d!.text!.trim());
  }

  @override
  Widget build(BuildContext context) {
    final i = widget.info;
    final color = i.permiteUsar ? kAzulOscuro : Theme.of(context).colorScheme.error;
    final cuerpo = Column(children: [
      Container(
        padding: const EdgeInsets.symmetric(horizontal: 22, vertical: 12),
        decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(20)),
        child: Image.asset('assets/img/logo_jb.png', width: 160),
      ),
      const SizedBox(height: 16),
      Card(
        elevation: 6,
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            Row(children: [
              Icon(i.permiteUsar ? Icons.verified_user : Icons.lock_clock, color: color, size: 30),
              const SizedBox(width: 10),
              Expanded(child: Text(widget.bloqueada ? 'Licencia requerida' : 'Activación de licencia', style: Theme.of(context).textTheme.titleLarge?.copyWith(color: color, fontWeight: FontWeight.bold))),
            ]),
            const SizedBox(height: 8),
            Text(i.resumen, style: TextStyle(color: color, fontWeight: FontWeight.w600)),
            if (widget.bloqueada)
              const Padding(
                padding: EdgeInsets.only(top: 8),
                child: Text('Los 15 días de prueba gratuita terminaron. Solicite un código de activación al autor del sistema enviándole el ID de este equipo. Sus datos NO se pierden.'),
              ),
            const Divider(height: 28),
            const Text('ID de este equipo', style: TextStyle(fontWeight: FontWeight.bold)),
            const SizedBox(height: 4),
            Row(children: [
              Expanded(child: SelectableText(i.idEquipo, style: const TextStyle(fontSize: 22, fontWeight: FontWeight.bold, letterSpacing: 1.5, color: kAzulOscuro))),
              IconButton(
                tooltip: 'Copiar',
                icon: const Icon(Icons.copy),
                onPressed: () {
                  Clipboard.setData(ClipboardData(text: i.idEquipo));
                  aviso(context, 'ID copiado');
                },
              ),
              IconButton(
                tooltip: 'Enviar por WhatsApp/correo',
                icon: const Icon(Icons.share),
                onPressed: () => Share.share('Solicito activación de JB-Activos. ID de equipo: ${i.idEquipo}'),
              ),
            ]),
            const SizedBox(height: 14),
            TextField(
              controller: _codigo,
              minLines: 3,
              maxLines: 6,
              style: const TextStyle(fontFamily: 'monospace', fontSize: 13),
              decoration: InputDecoration(
                labelText: 'Código de activación',
                hintText: 'Pegue aquí el código recibido',
                suffixIcon: IconButton(icon: const Icon(Icons.content_paste), tooltip: 'Pegar', onPressed: _pegar),
              ),
            ),
            const SizedBox(height: 12),
            FilledButton.icon(
              onPressed: _ocupado ? null : _activar,
              icon: const Icon(Icons.key),
              label: const Text('Activar'),
            ),
            if (widget.bloqueada)
              OutlinedButton.icon(
                onPressed: () async {
                  try {
                    final f = await BackupService.crear();
                    await compartirArchivo(f, texto: 'Respaldo JB-Activos');
                  } catch (e) {
                    if (context.mounted) aviso(context, mensajeError(e), error: true);
                  }
                },
                icon: const Icon(Icons.backup),
                label: const Text('Guardar un respaldo de mis datos'),
              ),
          ]),
        ),
      ),
    ]);
    if (widget.bloqueada) return FondoAcceso(hijo: cuerpo);
    return Scaffold(
      appBar: AppBar(title: const Text('Licencia')),
      body: Container(
        decoration: const BoxDecoration(gradient: LinearGradient(begin: Alignment.topCenter, end: Alignment.bottomCenter, colors: [kAzul, Color(0xFFEAF2FB)], stops: [0, .35])),
        child: SingleChildScrollView(padding: const EdgeInsets.all(16), child: Center(child: ConstrainedBox(constraints: const BoxConstraints(maxWidth: 460), child: cuerpo))),
      ),
    );
  }
}
