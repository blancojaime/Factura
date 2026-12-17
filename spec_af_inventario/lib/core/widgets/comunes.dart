import 'dart:io';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:sqflite/sqflite.dart';

import '../utils/foto_service.dart';

void aviso(BuildContext c, String msg, {bool error = false}) {
  ScaffoldMessenger.of(c)
    ..hideCurrentSnackBar()
    ..showSnackBar(SnackBar(
      content: Text(msg),
      backgroundColor: error ? Colors.red.shade700 : null,
      duration: Duration(seconds: error ? 6 : 3),
    ));
}

/// Traduce excepciones técnicas a mensajes entendibles.
String mensajeError(Object e) {
  if (e is DatabaseException) {
    final s = e.toString();
    if (s.contains('FOREIGN KEY')) {
      return 'No se puede completar: hay registros relacionados (por ejemplo, activos que usan este elemento).';
    }
    if (s.contains('UNIQUE')) return 'Ya existe un registro con ese código.';
  }
  return e.toString().replaceFirst('Exception: ', '');
}

Future<bool> confirmar(BuildContext c, String titulo, String mensaje, {String ok = 'Eliminar'}) async {
  final r = await showDialog<bool>(
    context: c,
    builder: (_) => AlertDialog(
      title: Text(titulo),
      content: Text(mensaje),
      actions: [
        TextButton(onPressed: () => Navigator.pop(c, false), child: const Text('Cancelar')),
        FilledButton(onPressed: () => Navigator.pop(c, true), child: Text(ok)),
      ],
    ),
  );
  return r ?? false;
}

String? requerido(String? v) => (v == null || v.trim().isEmpty) ? 'Campo obligatorio' : null;
String? soloDigitos(String? v) {
  if (v == null || v.trim().isEmpty) return 'Campo obligatorio';
  return RegExp(r'^\d+$').hasMatch(v.trim()) ? null : 'Solo dígitos';
}

String? nullSiVacio(String? s) => (s == null || s.trim().isEmpty) ? null : s.trim();

/// Selector de foto con miniatura: cámara, galería o quitar.
class FotoPicker extends StatelessWidget {
  const FotoPicker({super.key, required this.etiqueta, required this.ruta, required this.onChanged, this.prefijo = 'foto'});
  final String etiqueta;
  final String? ruta;
  final ValueChanged<String?> onChanged;
  final String prefijo;

  Future<void> _tomar(BuildContext c, ImageSource s) async {
    try {
      final nueva = await FotoService.capturar(s, prefijo: prefijo);
      if (nueva != null) onChanged(nueva);
    } catch (e) {
      if (c.mounted) aviso(c, 'No se pudo obtener la foto: $e', error: true);
    }
  }

  void _menu(BuildContext c) {
    showModalBottomSheet<void>(
      context: c,
      builder: (_) => SafeArea(
        child: Wrap(children: [
          ListTile(
            leading: const Icon(Icons.photo_camera),
            title: const Text('Tomar foto'),
            onTap: () {
              Navigator.pop(c);
              _tomar(c, ImageSource.camera);
            },
          ),
          ListTile(
            leading: const Icon(Icons.photo_library),
            title: const Text('Elegir de la galería'),
            onTap: () {
              Navigator.pop(c);
              _tomar(c, ImageSource.gallery);
            },
          ),
          if (ruta != null)
            ListTile(
              leading: const Icon(Icons.delete_outline),
              title: const Text('Quitar foto'),
              onTap: () {
                Navigator.pop(c);
                onChanged(null);
              },
            ),
        ]),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Column(mainAxisSize: MainAxisSize.min, children: [
      InkWell(
        onTap: () => _menu(context),
        child: Container(
          width: 96,
          height: 96,
          decoration: BoxDecoration(
            border: Border.all(color: Theme.of(context).colorScheme.outline),
            borderRadius: BorderRadius.circular(8),
          ),
          clipBehavior: Clip.antiAlias,
          child: ruta == null ? const Icon(Icons.add_a_photo_outlined, size: 32) : MiniaturaFoto(ruta: ruta!),
        ),
      ),
      const SizedBox(height: 4),
      Text(etiqueta, style: Theme.of(context).textTheme.labelSmall),
    ]);
  }
}

class MiniaturaFoto extends StatelessWidget {
  const MiniaturaFoto({super.key, required this.ruta, this.fit = BoxFit.cover});
  final String ruta;
  final BoxFit fit;

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<File>(
      future: FotoService.resolver(ruta),
      builder: (_, s) {
        final f = s.data;
        if (f == null || !f.existsSync()) return const Center(child: Icon(Icons.broken_image_outlined));
        return Image.file(f, fit: fit, cacheWidth: 400);
      },
    );
  }
}
