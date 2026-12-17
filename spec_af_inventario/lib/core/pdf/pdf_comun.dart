import 'dart:io';
import 'dart:typed_data';

import 'package:flutter/services.dart' show rootBundle;
import 'package:path/path.dart' as p;
import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;

import '../db/app_database.dart';

const meses = [
  'enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre',
  'octubre', 'noviembre', 'diciembre',
];

String fechaLarga(DateTime d) => '${d.day} de ${meses[d.month - 1]} de ${d.year}';

/// Fuentes Roboto incluidas en la app (soportan tildes, ñ, ¿ ¡, etc.).
class FuentesPdf {
  final pw.Font normal;
  final pw.Font negrita;
  final pw.Font cursiva;
  FuentesPdf(this.normal, this.negrita, this.cursiva);

  static Future<FuentesPdf> cargar() async {
    Future<pw.Font> f(String n) async => pw.Font.ttf(await rootBundle.load('assets/fonts/$n'));
    return FuentesPdf(await f('Roboto-Regular.ttf'), await f('Roboto-Bold.ttf'), await f('Roboto-Italic.ttf'));
  }

  pw.ThemeData get tema => pw.ThemeData.withFont(base: normal, bold: negrita, italic: cursiva, boldItalic: negrita);
}

/// Lee un logo guardado (ruta relativa) como imagen para PDF; `null` si no existe o es ilegible.
Future<pw.MemoryImage?> cargarLogo(String? rutaRelativa) async {
  if (rutaRelativa == null || rutaRelativa.isEmpty) return null;
  try {
    final base = (await AppDatabase.instance.docsDir()).path;
    final f = File(p.join(base, rutaRelativa));
    if (!await f.exists()) return null;
    return pw.MemoryImage(await f.readAsBytes());
  } catch (_) {
    return null;
  }
}

pw.MemoryImage? logoDesdeBytes(Uint8List? b) => b == null ? null : pw.MemoryImage(b);

const verdeInstitucional = PdfColor.fromInt(0xFF1B5E20);
const verdeClaro = PdfColor.fromInt(0xFFDCEFD3);
const verdeBanda = PdfColor.fromInt(0xFF90D870);
