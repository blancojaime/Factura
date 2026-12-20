import 'dart:typed_data';

import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;

import '../db/repository.dart';
import '../models/entidad.dart';
import 'pdf_comun.dart';

/// Reporte de códigos ANULADOS, agrupados por edificio y ambiente.
class ReporteAnuladosPdf {
  static Future<Uint8List> generar(List<Fila> anulados, ConfigEntidad cfg, {String? filtroTexto}) async {
    final fuentes = await FuentesPdf.cargar();
    final logoE = await cargarLogo(cfg.logo);
    final logoX = await cargarLogo(cfg.logoEjecutora);
    final doc = pw.Document(theme: fuentes.tema, title: 'Reporte de códigos anulados');

    final grupos = <String, List<Fila>>{};
    for (final a in anulados) {
      grupos.putIfAbsent('${a['cod_edif']} · ${a['des_edificio']}', () => []).add(a);
    }
    String f(Object? o) => (o ?? '').toString().split('T').first;

    doc.addPage(pw.MultiPage(
      pageFormat: PdfPageFormat.a4.landscape,
      margin: const pw.EdgeInsets.fromLTRB(30, 28, 30, 30),
      footer: (c) => pw.Text('Página ${c.pageNumber} de ${c.pagesCount}', style: const pw.TextStyle(fontSize: 8)),
      build: (_) => [
        encabezadoDoc(
          logoEntidad: logoE,
          logoEjecutora: logoX,
          entidad: cfg.nombre.isEmpty ? 'ENTIDAD' : cfg.nombre,
          titulo: 'REPORTE DE CÓDIGOS DE ACTIVOS FIJOS ANULADOS',
          subtitulo: filtroTexto,
        ),
        if (anulados.isEmpty) pw.Padding(padding: const pw.EdgeInsets.all(20), child: pw.Text('No hay códigos anulados.')),
        for (final e in grupos.entries) ...[
          seccionDoc('Edificio ${e.key}'),
          ...(() {
            final porAmb = <String, List<Fila>>{};
            for (final a in e.value) {
              porAmb.putIfAbsent('${a['cod_amb']} · ${a['des_ambiente']}', () => []).add(a);
            }
            return [
              for (final amb in porAmb.entries) ...[
                pw.Padding(
                  padding: const pw.EdgeInsets.only(top: 4, bottom: 2),
                  child: pw.Text('Ambiente ${amb.key}  (${amb.value.length} anulados)', style: pw.TextStyle(fontSize: 9.5, fontWeight: pw.FontWeight.bold)),
                ),
                pw.Table(
                  border: pw.TableBorder.all(width: 0.4),
                  columnWidths: const {
                    0: pw.FlexColumnWidth(1.6), 1: pw.FlexColumnWidth(3), 2: pw.FlexColumnWidth(2.2),
                    3: pw.FlexColumnWidth(2.4), 4: pw.FlexColumnWidth(1.2), 5: pw.FlexColumnWidth(1.6),
                  },
                  children: [
                    pw.TableRow(children: [thDoc('CÓDIGO ANULADO'), thDoc('DESCRIPCIÓN'), thDoc('AUXILIAR'), thDoc('MOTIVO'), thDoc('FECHA'), thDoc('ANULADO POR')]),
                    for (final a in amb.value)
                      pw.TableRow(children: [
                        tdDoc('${a['codigo_fmt']}', negrita: true),
                        tdDoc('${a['descripcion']}'),
                        tdDoc('${a['des_auxiliar']}'),
                        tdDoc('${a['motivo_anulacion'] ?? ''}'),
                        tdDoc(f(a['fecha_anulacion']), centro: true),
                        tdDoc('${a['anulado_por'] ?? ''}'),
                      ]),
                  ],
                ),
              ],
            ];
          })(),
        ],
        pw.SizedBox(height: 8),
        pw.Text('Total de códigos anulados: ${anulados.length}. Los correlativos anulados no se reutilizan.',
            style: pw.TextStyle(fontSize: 9, fontWeight: pw.FontWeight.bold)),
      ],
    ));
    return doc.save();
  }
}
