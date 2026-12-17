import 'dart:io';
import 'dart:math';

import 'package:flutter_image_compress/flutter_image_compress.dart';
import 'package:image_picker/image_picker.dart';
import 'package:path/path.dart' as p;

import '../db/app_database.dart';
import '../db/repository.dart';

/// Captura y comprime fotos. Se guardan en `<docs>/fotos/` y en la BD se almacena la
/// ruta RELATIVA (`fotos/archivo.jpg`) para que los respaldos sean portables.
class FotoService {
  static const carpeta = 'fotos';
  static const ladoMax = 1200; // px (rango objetivo 800-1200)
  static const calidad = 75;

  static Future<Directory> dir() async {
    final base = await AppDatabase.instance.docsDir();
    final d = Directory(p.join(base.path, carpeta));
    if (!await d.exists()) await d.create(recursive: true);
    return d;
  }

  static Future<File> resolver(String rutaRelativa) async {
    final base = await AppDatabase.instance.docsDir();
    return File(p.join(base.path, rutaRelativa));
  }

  /// Toma/elige una foto, la comprime a ≤1200 px y devuelve la ruta relativa, o `null` si se cancela.
  static Future<String?> capturar(ImageSource fuente, {String prefijo = 'foto'}) async {
    final x = await ImagePicker().pickImage(source: fuente);
    if (x == null) return null;
    final d = await dir();
    // El código del inventariador y un sufijo aleatorio evitan nombres repetidos al consolidar equipos.
    final inv = (await Repository(AppDatabase.instance).getEntidad()).codInventariador;
    final rnd = Random().nextInt(0xFFFF).toRadixString(16).padLeft(4, '0');
    final nombre = '${prefijo}_${inv}_${DateTime.now().millisecondsSinceEpoch}_$rnd.jpg';
    final destino = p.join(d.path, nombre);
    XFile? comprimida;
    try {
      comprimida = await FlutterImageCompress.compressAndGetFile(
        x.path,
        destino,
        minWidth: ladoMax,
        minHeight: ladoMax,
        quality: calidad,
        format: CompressFormat.jpeg,
      );
    } catch (_) {
      comprimida = null;
    }
    if (comprimida == null) {
      await File(x.path).copy(destino); // sin compresión disponible: se conserva el original
    }
    return p.join(carpeta, nombre);
  }

  static Future<void> borrar(String? rutaRelativa) async {
    if (rutaRelativa == null || rutaRelativa.isEmpty) return;
    final f = await resolver(rutaRelativa);
    if (await f.exists()) await f.delete();
  }

  /// Captura un logo (PNG, lado ≤ 600 px, conserva transparencia) en `config/`.
  static Future<String?> capturarLogo(ImageSource fuente, {String prefijo = 'logo'}) async {
    final x = await ImagePicker().pickImage(source: fuente);
    if (x == null) return null;
    final base = await AppDatabase.instance.docsDir();
    final d = Directory(p.join(base.path, 'config'));
    if (!await d.exists()) await d.create(recursive: true);
    final nombre = '${prefijo}_${DateTime.now().millisecondsSinceEpoch}.png';
    final destino = p.join(d.path, nombre);
    XFile? c;
    try {
      c = await FlutterImageCompress.compressAndGetFile(x.path, destino,
          minWidth: 600, minHeight: 600, quality: 90, format: CompressFormat.png);
    } catch (_) {
      c = null;
    }
    if (c == null) await File(x.path).copy(destino);
    return p.join('config', nombre);
  }
}
