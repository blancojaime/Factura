import 'dart:typed_data';

import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;

import '../db/repository.dart';
import '../models/entidad.dart';
import 'pdf_comun.dart';

/// Hoja de stickers (A4). Cada sticker: entidad, código, logo + sigla, edificio,
/// ambiente, auxiliar y QR con el código. Por defecto 3 columnas × 8 filas = 24 por hoja.
class EtiquetasPdf {
  /// [activos] son filas de `Repository.activos()` (con `codigo_fmt`, `des_edificio`, etc.).
  /// [posicionInicial] (0-based) permite reutilizar una hoja de stickers ya usada parcialmente.
  static Future<Uint8List> generar(
    List<Fila> activos,
    ConfigEntidad cfg, {
    Uint8List? logoBytes,
    int posicionInicial = 0,
    bool bordes = true,
  }) async {
    final fuentes = await FuentesPdf.cargar();
    final logo = logoBytes != null ? logoDesdeBytes(logoBytes) : await cargarLogo(cfg.logo);
    final cols = cfg.etiquetaCols;
    final filas = cfg.etiquetaFilas;
    final porHoja = cols * filas;
    const margen = 8.0 * PdfPageFormat.mm;
    const fmt = PdfPageFormat.a4;
    final anchoCelda = (fmt.width - 2 * margen) / cols;
    final altoCelda = (fmt.height - 2 * margen) / filas;

    final celdas = <Fila?>[
      ...List<Fila?>.filled(posicionInicial.clamp(0, porHoja - 1), null),
      ...activos,
    ];
    final doc = pw.Document(theme: fuentes.tema, title: 'Etiquetas de activos fijos', author: cfg.nombre);
    for (var i = 0; i < celdas.length; i += porHoja) {
      final pagina = celdas.sublist(i, i + porHoja > celdas.length ? celdas.length : i + porHoja);
      doc.addPage(pw.Page(
        pageFormat: fmt,
        margin: const pw.EdgeInsets.all(margen),
        build: (_) => pw.Column(children: [
          for (var r = 0; r < filas; r++)
            pw.Row(children: [
              for (var c = 0; c < cols; c++)
                () {
                  final idx = r * cols + c;
                  final a = idx < pagina.length ? pagina[idx] : null;
                  return pw.SizedBox(
                    width: anchoCelda,
                    height: altoCelda,
                    child: a == null ? null : _etiqueta(a, cfg, logo, anchoCelda, altoCelda, bordes),
                  );
                }(),
            ]),
        ]),
      ));
    }
    if (celdas.isEmpty) {
      doc.addPage(pw.Page(build: (_) => pw.Center(child: pw.Text('Sin etiquetas'))));
    }
    return doc.save();
  }

  static pw.Widget _etiqueta(Fila a, ConfigEntidad cfg, pw.MemoryImage? logo, double w, double h, bool bordes) {
    final escala = (w / (63 * PdfPageFormat.mm)).clamp(0.8, 1.3);
    final qr = (h * 0.5).clamp(0, w * 0.34).toDouble();
    final codigo = a['codigo_fmt'].toString();
    pw.Widget texto(String t, double size, {bool bold = true, int lines = 2}) => pw.Text(
          t.toUpperCase(),
          textAlign: pw.TextAlign.center,
          maxLines: lines,
          style: pw.TextStyle(fontSize: size * escala, fontWeight: bold ? pw.FontWeight.bold : pw.FontWeight.normal, lineSpacing: 0),
        );

    return pw.Container(
      margin: const pw.EdgeInsets.all(2),
      padding: const pw.EdgeInsets.symmetric(horizontal: 3, vertical: 2),
      decoration: bordes ? pw.BoxDecoration(border: pw.Border.all(color: PdfColors.grey400, width: 0.4)) : null,
      child: pw.Column(mainAxisAlignment: pw.MainAxisAlignment.start, children: [
        pw.Text(cfg.nombre.toUpperCase(), textAlign: pw.TextAlign.center, maxLines: 2, style: pw.TextStyle(fontSize: 6.2 * escala)),
        pw.SizedBox(height: 1),
        pw.Text(codigo, style: pw.TextStyle(fontSize: 12 * escala, fontWeight: pw.FontWeight.bold)),
        pw.SizedBox(height: 1),
        pw.Expanded(
          child: pw.Row(crossAxisAlignment: pw.CrossAxisAlignment.center, children: [
            pw.SizedBox(
              width: w * 0.27,
              child: pw.Row(children: [
                if (logo != null) pw.Expanded(child: pw.Image(logo, fit: pw.BoxFit.contain)) else pw.Spacer(),
                if (cfg.sigla.isNotEmpty)
                  pw.Container(
                    width: 8 * escala,
                    color: verdeInstitucional,
                    padding: const pw.EdgeInsets.symmetric(vertical: 1),
                    child: pw.Column(
                      mainAxisAlignment: pw.MainAxisAlignment.spaceEvenly,
                      children: [
                        for (final ch in cfg.sigla.toUpperCase().split('').take(6))
                          pw.Text(ch, style: pw.TextStyle(color: PdfColors.white, fontSize: 7 * escala, fontWeight: pw.FontWeight.bold)),
                      ],
                    ),
                  ),
              ]),
            ),
            pw.Expanded(
              child: pw.Padding(
                padding: const pw.EdgeInsets.symmetric(horizontal: 2),
                child: pw.Column(mainAxisAlignment: pw.MainAxisAlignment.spaceEvenly, children: [
                  texto(a['des_edificio'].toString(), 4.8, lines: 3),
                  texto(a['des_ambiente'].toString(), 6.2),
                  texto(a['des_auxiliar'].toString(), 6.2),
                ]),
              ),
            ),
            pw.BarcodeWidget(
              barcode: pw.Barcode.qrCode(errorCorrectLevel: pw.BarcodeQRCorrectionLevel.medium),
              data: codigo,
              width: qr,
              height: qr,
              drawText: false,
            ),
          ]),
        ),
      ]),
    );
  }
}
