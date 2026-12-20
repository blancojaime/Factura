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

// ───────────── Bloques compartidos por los PDF nuevos (JB-Activos) ─────────────

/// Encabezado institucional: logo de la entidad, título y subtítulo.
pw.Widget encabezadoDoc({
  required pw.MemoryImage? logoEntidad,
  required pw.MemoryImage? logoEjecutora,
  required String entidad,
  required String titulo,
  String? subtitulo,
  String? numero,
}) {
  return pw.Column(children: [
    pw.Row(crossAxisAlignment: pw.CrossAxisAlignment.start, children: [
      pw.SizedBox(width: 90, height: 48, child: logoEntidad == null ? null : pw.Image(logoEntidad, fit: pw.BoxFit.contain, alignment: pw.Alignment.centerLeft)),
      pw.Expanded(
        child: pw.Column(children: [
          pw.Text(entidad.toUpperCase(), textAlign: pw.TextAlign.center, style: pw.TextStyle(fontSize: 11, fontWeight: pw.FontWeight.bold)),
          pw.SizedBox(height: 3),
          pw.Text(titulo, textAlign: pw.TextAlign.center, style: pw.TextStyle(fontSize: 14, fontWeight: pw.FontWeight.bold, color: verdeInstitucional)),
          if (subtitulo != null) pw.Text(subtitulo, textAlign: pw.TextAlign.center, style: const pw.TextStyle(fontSize: 9)),
        ]),
      ),
      pw.SizedBox(
        width: 90,
        height: 48,
        child: pw.Column(crossAxisAlignment: pw.CrossAxisAlignment.end, children: [
          if (logoEjecutora != null) pw.SizedBox(height: 34, child: pw.Image(logoEjecutora, fit: pw.BoxFit.contain, alignment: pw.Alignment.centerRight)),
          if (numero != null) pw.Text(numero, style: pw.TextStyle(fontSize: 9, fontWeight: pw.FontWeight.bold)),
        ]),
      ),
    ]),
    pw.SizedBox(height: 4),
    pw.Container(height: 2, color: verdeBanda),
    pw.SizedBox(height: 8),
  ]);
}

/// Franja de título de sección.
pw.Widget seccionDoc(String t) => pw.Container(
      width: double.infinity,
      margin: const pw.EdgeInsets.only(top: 8, bottom: 3),
      padding: const pw.EdgeInsets.symmetric(horizontal: 5, vertical: 2.5),
      color: verdeClaro,
      child: pw.Text(t.toUpperCase(), style: pw.TextStyle(fontSize: 9, fontWeight: pw.FontWeight.bold, color: verdeInstitucional)),
    );

/// Par etiqueta: valor en filas de dos columnas.
pw.Widget paresDoc(List<(String, String)> pares, {int columnas = 2}) {
  final filas = <pw.TableRow>[];
  for (var i = 0; i < pares.length; i += columnas) {
    filas.add(pw.TableRow(children: [
      for (var j = i; j < i + columnas; j++)
        pw.Padding(
          padding: const pw.EdgeInsets.symmetric(horizontal: 4, vertical: 2.5),
          child: j < pares.length
              ? pw.RichText(
                  text: pw.TextSpan(children: [
                  pw.TextSpan(text: '${pares[j].$1}: ', style: pw.TextStyle(fontSize: 8.5, fontWeight: pw.FontWeight.bold, color: PdfColors.grey800)),
                  pw.TextSpan(text: pares[j].$2.isEmpty ? '—' : pares[j].$2, style: const pw.TextStyle(fontSize: 9)),
                ]))
              : pw.SizedBox(),
        ),
    ]));
  }
  return pw.Table(border: pw.TableBorder.all(width: 0.3, color: PdfColors.grey500), children: filas);
}

/// Cuadro de firmas (n cajas iguales).
pw.Widget firmasDoc(List<(String, String)> firmantes, {double alto = 64}) => pw.Row(children: [
      for (final f in firmantes)
        pw.Expanded(
          child: pw.Container(
            height: alto,
            margin: const pw.EdgeInsets.symmetric(horizontal: 3),
            padding: const pw.EdgeInsets.all(3),
            decoration: pw.BoxDecoration(border: pw.Border.all(width: 0.5)),
            child: pw.Column(mainAxisAlignment: pw.MainAxisAlignment.end, children: [
              pw.Divider(thickness: 0.4, height: 2),
              if (f.$1.isNotEmpty) pw.Text(f.$1, textAlign: pw.TextAlign.center, style: pw.TextStyle(fontSize: 7.5, fontWeight: pw.FontWeight.bold)),
              pw.Text(f.$2, textAlign: pw.TextAlign.center, style: const pw.TextStyle(fontSize: 7)),
            ]),
          ),
        ),
    ]);

/// Celdas de cabecera y de datos para tablas simples.
pw.Widget thDoc(String t) => pw.Container(
      color: PdfColors.grey300,
      padding: const pw.EdgeInsets.symmetric(vertical: 3, horizontal: 2),
      child: pw.Center(child: pw.Text(t, textAlign: pw.TextAlign.center, style: pw.TextStyle(fontWeight: pw.FontWeight.bold, fontSize: 8))),
    );
pw.Widget tdDoc(String t, {bool centro = false, bool negrita = false}) => pw.Padding(
      padding: const pw.EdgeInsets.symmetric(horizontal: 3, vertical: 2.5),
      child: pw.Text(t,
          textAlign: centro ? pw.TextAlign.center : pw.TextAlign.left,
          style: pw.TextStyle(fontSize: 8.5, fontWeight: negrita ? pw.FontWeight.bold : pw.FontWeight.normal)),
    );

pw.Widget pieDoc(ConfigEntidadPie cfg) => pw.Column(children: [
      if (cfg.direccion.isNotEmpty) pw.Text(cfg.direccion, style: pw.TextStyle(fontSize: 8, fontStyle: pw.FontStyle.italic)),
      if (cfg.email.isNotEmpty || cfg.celular.isNotEmpty)
        pw.Text([if (cfg.email.isNotEmpty) 'Email: ${cfg.email}', if (cfg.celular.isNotEmpty) 'Celular: ${cfg.celular}'].join(' · '),
            style: pw.TextStyle(fontSize: 8, fontStyle: pw.FontStyle.italic)),
    ]);

class ConfigEntidadPie {
  final String direccion;
  final String email;
  final String celular;
  const ConfigEntidadPie(this.direccion, this.email, this.celular);
}

/// Lee una foto guardada (ruta relativa) y la entrega como imagen para PDF.
Future<pw.MemoryImage?> cargarFoto(String? ruta) => cargarLogo(ruta);
