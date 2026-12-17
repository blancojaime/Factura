import 'dart:typed_data';

import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;

import '../db/repository.dart';
import '../models/entidad.dart';
import 'pdf_comun.dart';

class Firmante {
  final String nombre;
  final String cargo;
  const Firmante(this.nombre, this.cargo);
  Map<String, String> toJson() => {'nombre': nombre, 'cargo': cargo};
  factory Firmante.fromJson(Map<String, dynamic> j) => Firmante('${j['nombre'] ?? ''}', '${j['cargo'] ?? ''}');
}

/// Acta de Visita: constancia de la visita al edificio (unidad educativa, establecimiento de
/// salud, módulo policial u otros), con los ambientes inventariados y cuadro de firmas.
class ActaVisitaPdf {
  static Future<Uint8List> generar({
    required ConfigEntidad cfg,
    required String edificio,
    required String? sectorTipo, // p. ej. "Establecimiento de Salud"
    required DateTime? fecha, // null → línea punteada para completar a mano
    required List<Fila> ambientes, // cod_amb, des_ambiente, cantidad, responsable
    required List<Firmante> firmantes,
    Uint8List? logoEntidadBytes,
    Uint8List? logoEjecutoraBytes,
  }) async {
    final fuentes = await FuentesPdf.cargar();
    final logoE = logoEntidadBytes != null ? logoDesdeBytes(logoEntidadBytes) : await cargarLogo(cfg.logo);
    final logoX = logoEjecutoraBytes != null ? logoDesdeBytes(logoEjecutoraBytes) : await cargarLogo(cfg.logoEjecutora);
    final doc = pw.Document(theme: fuentes.tema, title: 'Acta de Visita - $edificio', author: cfg.ejecutora);

    final entidad = cfg.nombre.isEmpty ? 'LA ENTIDAD' : cfg.nombre;
    final fechaTxt = fecha == null ? '……………………….…………………………………………' : fechaLarga(fecha);
    final ejecutora = cfg.ejecutora.isEmpty ? 'la Unidad Ejecutora' : 'la Unidad Ejecutora (${cfg.ejecutora})';
    final sigla = cfg.sigla.isEmpty ? '' : ' ${cfg.sigla}';

    pw.Widget th(String t) => pw.Container(
          color: PdfColors.grey300,
          padding: const pw.EdgeInsets.symmetric(vertical: 3),
          child: pw.Center(child: pw.Text(t, style: pw.TextStyle(fontWeight: pw.FontWeight.bold, fontSize: 10))),
        );
    pw.Widget td(String t, {bool centro = false}) => pw.Padding(
          padding: const pw.EdgeInsets.symmetric(horizontal: 4, vertical: 4),
          child: pw.Text(t, textAlign: centro ? pw.TextAlign.center : pw.TextAlign.left, style: const pw.TextStyle(fontSize: 9.5)),
        );

    final filasAmb = ambientes.length < 5
        ? [...ambientes, ...List<Fila>.generate(5 - ambientes.length, (_) => <String, Object?>{})]
        : ambientes;

    final firmas = [...firmantes];
    while (firmas.length < 6) {
      firmas.add(const Firmante('', ''));
    }
    pw.Widget caja(Firmante f) => pw.Container(
          height: 78,
          padding: const pw.EdgeInsets.all(4),
          decoration: pw.BoxDecoration(border: pw.Border.all(width: 0.6)),
          child: pw.Column(mainAxisAlignment: pw.MainAxisAlignment.end, children: [
            pw.Divider(thickness: 0.4, height: 2),
            if (f.nombre.isNotEmpty) pw.Text(f.nombre, textAlign: pw.TextAlign.center, style: pw.TextStyle(fontSize: 8, fontWeight: pw.FontWeight.bold)),
            if (f.cargo.isNotEmpty) pw.Text(f.cargo, textAlign: pw.TextAlign.center, style: const pw.TextStyle(fontSize: 7.5)),
          ]),
        );

    doc.addPage(pw.MultiPage(
      pageFormat: PdfPageFormat.a4,
      margin: const pw.EdgeInsets.fromLTRB(56, 36, 56, 40),
      footer: (_) => pw.Column(children: [
        if (cfg.pieDireccion.isNotEmpty) pw.Text(cfg.pieDireccion, style: pw.TextStyle(fontSize: 8.5, fontStyle: pw.FontStyle.italic)),
        if (cfg.pieEmail.isNotEmpty) pw.Text('Email: ${cfg.pieEmail}', style: pw.TextStyle(fontSize: 8.5, fontStyle: pw.FontStyle.italic)),
        if (cfg.pieCelular.isNotEmpty) pw.Text('Celular: ${cfg.pieCelular}', style: pw.TextStyle(fontSize: 8.5, fontStyle: pw.FontStyle.italic)),
      ]),
      build: (_) => [
        pw.Row(mainAxisAlignment: pw.MainAxisAlignment.spaceBetween, crossAxisAlignment: pw.CrossAxisAlignment.start, children: [
          pw.SizedBox(width: 130, height: 56, child: logoX == null ? null : pw.Image(logoX, fit: pw.BoxFit.contain, alignment: pw.Alignment.centerLeft)),
          pw.SizedBox(width: 130, height: 56, child: logoE == null ? null : pw.Image(logoE, fit: pw.BoxFit.contain, alignment: pw.Alignment.centerRight)),
        ]),
        pw.SizedBox(height: 14),
        pw.Text(
          '${cfg.tituloServicio}\n${entidad.toUpperCase()}',
          textAlign: pw.TextAlign.center,
          style: pw.TextStyle(fontSize: 13, fontWeight: pw.FontWeight.bold),
        ),
        pw.SizedBox(height: 16),
        pw.Container(
          width: double.infinity,
          decoration: pw.BoxDecoration(color: PdfColors.grey200, border: pw.Border.all(width: 0.8)),
          padding: const pw.EdgeInsets.symmetric(vertical: 5),
          child: pw.Text('ACTA DE VISITA', textAlign: pw.TextAlign.center, style: pw.TextStyle(fontSize: 14, fontWeight: pw.FontWeight.bold)),
        ),
        pw.SizedBox(height: 16),
        pw.Text(
          'De acuerdo con el cronograma aprobado para la ejecución de las visitas a Establecimientos de Salud, '
          'Unidades Educativas, Módulos Policiales y otras edificaciones, del Servicio de Inventariación, '
          'Codificación, Avalúo y Revalúo Técnico de Activos Fijos del $entidad$sigla.',
          textAlign: pw.TextAlign.justify,
          style: const pw.TextStyle(fontSize: 11, lineSpacing: 3),
        ),
        pw.SizedBox(height: 8),
        pw.Text(
          'En fecha $fechaTxt el equipo de trabajo de $ejecutora, responsables de la Inventariación, '
          'codificación y otros procedimientos de este servicio de consultoría, visitó '
          '${sectorTipo == null || sectorTipo.isEmpty ? 'el edificio' : sectorTipo.toLowerCase()} "$edificio" y '
          'se han obtenido los siguientes resultados producto de la ejecución de estos procedimientos:',
          textAlign: pw.TextAlign.justify,
          style: const pw.TextStyle(fontSize: 11, lineSpacing: 3),
        ),
        pw.SizedBox(height: 14),
        pw.Table(
          border: pw.TableBorder.all(width: 0.6),
          columnWidths: const {0: pw.FlexColumnWidth(2.2), 1: pw.FlexColumnWidth(1.2), 2: pw.FlexColumnWidth(2)},
          children: [
            pw.TableRow(children: [th('COD AMBIENTE'), th('CANTIDAD'), th('RESPONSABLE')]),
            for (final a in filasAmb)
              pw.TableRow(children: [
                td(a.isEmpty ? '' : '${a['cod_amb']} · ${a['des_ambiente']}'),
                td(a.isEmpty ? '' : '${a['cantidad']}', centro: true),
                td(a.isEmpty ? '' : '${a['responsable'] ?? ''}'),
              ]),
            if (ambientes.isNotEmpty)
              pw.TableRow(children: [
                td('TOTAL', centro: true),
                td('${ambientes.fold<int>(0, (s, a) => s + ((a['cantidad'] as num?)?.toInt() ?? 0))}', centro: true),
                td(''),
              ]),
          ],
        ),
        pw.SizedBox(height: 14),
        pw.Text(
          'En el lugar fuimos asistidos por personal de la institución como autoridades, quienes han permitido '
          'el ingreso a ambientes y brindaron la información sobre los activos fijos objeto de este servicio de '
          'consultoría, como constancia de visita se firma al pie los representantes:',
          textAlign: pw.TextAlign.justify,
          style: const pw.TextStyle(fontSize: 11, lineSpacing: 3),
        ),
        pw.SizedBox(height: 12),
        pw.Table(columnWidths: const {0: pw.FlexColumnWidth(), 1: pw.FlexColumnWidth(), 2: pw.FlexColumnWidth()}, children: [
          for (var i = 0; i < firmas.length; i += 3) pw.TableRow(children: [for (var j = i; j < i + 3; j++) caja(firmas[j])]),
        ]),
      ],
    ));
    return doc.save();
  }
}
