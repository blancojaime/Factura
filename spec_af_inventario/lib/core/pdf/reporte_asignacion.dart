import 'dart:typed_data';

import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;

import '../db/repository.dart';
import '../models/entidad.dart';
import 'pdf_comun.dart';

class FilaAsignacion {
  final String ambiente;
  final String? auxiliar; // null en subtotales y total general
  final Map<String, int> porEstado;
  final int total;
  final bool subtotal;
  final bool general;
  const FilaAsignacion(this.ambiente, this.auxiliar, this.porEstado, this.total, {this.subtotal = false, this.general = false});
}

/// Tabla dinámica: ambiente → auxiliar × estado, con subtotales por ambiente y total general.
class ReporteAsignacion {
  final List<String> estados;
  final List<FilaAsignacion> filas;
  ReporteAsignacion(this.estados, this.filas);

  /// [rows]: filas de `Repository.asignacionFilas` (ambiente, auxiliar, estado, n) ordenadas por ambiente.
  static ReporteAsignacion construir(List<Fila> rows) {
    final estados = <String>{for (final r in rows) r['estado'].toString()}.toList()..sort();
    final filas = <FilaAsignacion>[];
    final general = {for (final e in estados) e: 0};
    var totalGeneral = 0;

    final porAmb = <String, List<Fila>>{};
    for (final r in rows) {
      porAmb.putIfAbsent(r['ambiente'].toString(), () => []).add(r);
    }
    for (final amb in porAmb.entries) {
      final porAux = <String, Map<String, int>>{};
      for (final r in amb.value) {
        final m = porAux.putIfAbsent(r['auxiliar'].toString(), () => {});
        m[r['estado'].toString()] = (m[r['estado'].toString()] ?? 0) + (r['n'] as num).toInt();
      }
      final sub = {for (final e in estados) e: 0};
      var subTotal = 0;
      var primera = true;
      for (final a in (porAux.keys.toList()..sort())) {
        final m = porAux[a]!;
        final t = m.values.fold<int>(0, (s, v) => s + v);
        filas.add(FilaAsignacion(primera ? amb.key : '', a, m, t));
        primera = false;
        for (final e in m.entries) {
          sub[e.key] = sub[e.key]! + e.value;
          general[e.key] = general[e.key]! + e.value;
        }
        subTotal += t;
      }
      totalGeneral += subTotal;
      filas.add(FilaAsignacion('Total ${amb.key}', null, sub, subTotal, subtotal: true));
    }
    filas.add(FilaAsignacion('Total general', null, general, totalGeneral, general: true));
    return ReporteAsignacion(estados, filas);
  }
}

class ReporteAsignacionPdf {
  /// Un bloque (con su propia paginación) por edificio. [edificios]: nombre → filas de asignación.
  static Future<Uint8List> generar(
    List<({String nombre, List<Fila> filas})> edificios,
    ConfigEntidad cfg,
  ) async {
    final fuentes = await FuentesPdf.cargar();
    final doc = pw.Document(theme: fuentes.tema, title: 'Reporte de Asignación de Activos Fijos', author: cfg.nombre);
    final titulo = cfg.sigla.isEmpty ? cfg.nombre.toUpperCase() : '${cfg.nombre.toUpperCase()} - ${cfg.sigla.toUpperCase()}';

    for (final e in edificios) {
      final rep = ReporteAsignacion.construir(e.filas);
      doc.addPage(pw.MultiPage(
        pageFormat: PdfPageFormat.a4,
        margin: const pw.EdgeInsets.fromLTRB(28, 28, 28, 34),
        header: (_) => pw.Column(crossAxisAlignment: pw.CrossAxisAlignment.stretch, children: [
          pw.Container(
            color: verdeBanda,
            padding: const pw.EdgeInsets.symmetric(vertical: 6, horizontal: 6),
            child: pw.Column(children: [
              pw.Text(titulo, style: pw.TextStyle(fontSize: 12, fontWeight: pw.FontWeight.bold), textAlign: pw.TextAlign.center),
              pw.SizedBox(height: 2),
              pw.Text(
                'ASIGNACIÓN DE ACTIVOS FIJOS DEL PROCESO DE INVENTARIACIÓN Y CODIFICACIÓN DE ACTIVOS FIJOS DE ${e.nombre.toUpperCase()}',
                style: pw.TextStyle(fontSize: 8.5, fontWeight: pw.FontWeight.bold),
                textAlign: pw.TextAlign.center,
              ),
            ]),
          ),
          pw.SizedBox(height: 8),
          pw.Container(
            color: verdeClaro,
            padding: const pw.EdgeInsets.symmetric(vertical: 3, horizontal: 4),
            child: pw.Row(children: [
              pw.SizedBox(width: 150, child: pw.Text('DES. EDIFICIO', style: pw.TextStyle(fontSize: 8.5, fontWeight: pw.FontWeight.bold))),
              pw.Expanded(child: pw.Text(e.nombre.toUpperCase(), style: pw.TextStyle(fontSize: 8.5, fontWeight: pw.FontWeight.bold))),
            ]),
          ),
          pw.SizedBox(height: 8),
        ]),
        footer: (ctx) => pw.Align(
          alignment: pw.Alignment.centerRight,
          child: pw.Text('Página ${ctx.pageNumber} de ${ctx.pagesCount}', style: const pw.TextStyle(fontSize: 7, color: PdfColors.grey700)),
        ),
        build: (_) => [
          if (e.filas.isEmpty)
            pw.Text('Este edificio aún no tiene activos registrados.')
          else
            _tabla(rep),
        ],
      ));
    }
    if (edificios.isEmpty) {
      doc.addPage(pw.Page(build: (_) => pw.Center(child: pw.Text('Sin datos'))));
    }
    return doc.save();
  }

  static pw.Widget _tabla(ReporteAsignacion rep) {
    final n = rep.estados.length;
    const fs = 7.5;
    pw.Widget celda(String t, {bool bold = false, bool derecha = false}) => pw.Padding(
          padding: const pw.EdgeInsets.symmetric(horizontal: 3, vertical: 1.8),
          child: pw.Text(t, textAlign: derecha ? pw.TextAlign.right : pw.TextAlign.left, style: pw.TextStyle(fontSize: fs, fontWeight: bold ? pw.FontWeight.bold : pw.FontWeight.normal)),
        );
    final widths = <int, pw.TableColumnWidth>{
      0: const pw.FlexColumnWidth(3),
      1: const pw.FlexColumnWidth(3.4),
      for (var i = 0; i < n; i++) 2 + i: const pw.FixedColumnWidth(46),
      2 + n: const pw.FixedColumnWidth(54),
    };
    return pw.Table(
      border: pw.TableBorder.all(color: PdfColors.grey600, width: 0.4),
      columnWidths: widths,
      children: [
        pw.TableRow(children: [
          celda('DES AMBIENTE'),
          celda('DES AUXILIAR'),
          for (final e in rep.estados) celda(e, derecha: true),
          celda('Total general', derecha: true),
        ]),
        for (final f in rep.filas)
          pw.TableRow(
            decoration: (f.subtotal || f.general) ? const pw.BoxDecoration(color: verdeClaro) : null,
            children: [
              if (f.subtotal || f.general) ...[
                celda(f.ambiente, bold: f.general || f.subtotal),
                celda(''),
              ] else ...[
                celda(f.ambiente),
                celda(f.auxiliar ?? ''),
              ],
              for (final e in rep.estados)
                celda((f.porEstado[e] ?? 0) == 0 ? '' : '${f.porEstado[e]}', derecha: true, bold: f.subtotal || f.general),
              celda('${f.total}', derecha: true, bold: f.subtotal || f.general),
            ],
          ),
      ],
    );
  }
}
