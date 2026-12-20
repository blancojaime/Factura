import 'dart:typed_data';

import 'package:intl/intl.dart';
import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;

import '../db/repository.dart';
import '../models/entidad.dart';
import '../models/ficha_tecnica.dart';
import 'pdf_comun.dart';

/// Reporte individual de un activo fijo (PDF). Para vehículos e inmuebles incluye los datos
/// técnicos y el cuadro básico para el revalúo/avalúo técnico, con 4 fotografías.
class FichaActivoPdf {
  static Future<Uint8List> generar(Fila a, ConfigEntidad cfg) async {
    final fuentes = await FuentesPdf.cargar();
    final logoE = await cargarLogo(cfg.logo);
    final logoX = await cargarLogo(cfg.logoEjecutora);
    final tipo = (a['tipo_ficha'] as String?) ?? kFichaGeneral;
    final datos = decodificarDatosTec(a['datos_tec'] as String?);
    final nFotos = tipo == kFichaGeneral ? 3 : 4;
    final etiquetas = etiquetasFotos(tipo);
    final fotos = <pw.MemoryImage?>[
      for (var i = 1; i <= nFotos; i++) await cargarFoto(a['foto_$i'] as String?),
    ];
    final fotoSerie = await cargarFoto(a['foto_serie'] as String?);
    final money = NumberFormat('#,##0.00', 'es');
    String t(Object? o) => (o ?? '').toString();
    String dim() {
      final v = [a['alto'], a['ancho'], a['largo']].map((x) => x == null ? '—' : '$x').toList();
      return a['alto'] == null && a['ancho'] == null && a['largo'] == null ? '' : '${v[0]} × ${v[1]} × ${v[2]} m';
    }

    final cant = (a['cantidad'] as num?) ?? 1;
    final costo = (a['costo_unit'] as num?) ?? 0;
    final anulado = (a['anulado'] as num?) == 1;
    final titulo = switch (tipo) {
      kFichaVehiculo => 'FICHA TÉCNICA DE VEHÍCULO PARA REVALÚO TÉCNICO',
      kFichaInmueble => 'FICHA TÉCNICA DE INMUEBLE PARA AVALÚO TÉCNICO',
      _ => 'FICHA INDIVIDUAL DE ACTIVO FIJO',
    };

    final doc = pw.Document(theme: fuentes.tema, title: '$titulo ${a['codigo_fmt']}', author: cfg.ejecutora);

    pw.Widget fotoCaja(int i) => pw.Expanded(
          child: pw.Container(
            height: 118,
            margin: const pw.EdgeInsets.symmetric(horizontal: 2),
            decoration: pw.BoxDecoration(border: pw.Border.all(width: 0.4, color: PdfColors.grey600)),
            child: pw.Column(children: [
              pw.Expanded(
                child: fotos[i] == null
                    ? pw.Center(child: pw.Text('Sin foto', style: const pw.TextStyle(fontSize: 8, color: PdfColors.grey600)))
                    : pw.Padding(padding: const pw.EdgeInsets.all(1), child: pw.Image(fotos[i]!, fit: pw.BoxFit.contain)),
              ),
              pw.Container(width: double.infinity, color: PdfColors.grey200, padding: const pw.EdgeInsets.all(2),
                  child: pw.Text(etiquetas[i], textAlign: pw.TextAlign.center, style: const pw.TextStyle(fontSize: 7.5))),
            ]),
          ),
        );

    List<pw.Widget> seccionesTec() {
      final out = <pw.Widget>[];
      final porSeccion = <String, List<CampoTec>>{};
      for (final c in camposDe(tipo)) {
        porSeccion.putIfAbsent(c.seccion, () => []).add(c);
      }
      for (final e in porSeccion.entries) {
        out.add(seccionDoc(e.key));
        out.add(paresDoc([
          for (final c in e.value.where((c) => c.tipo != TipoCampo.largo))
            (c.etiqueta, datos[c.clave] == null ? '' : '${datos[c.clave]}${c.unidad != null ? ' ${c.unidad}' : ''}'),
        ]));
        for (final c in e.value.where((c) => c.tipo == TipoCampo.largo)) {
          out.add(pw.Container(
            width: double.infinity,
            margin: const pw.EdgeInsets.only(top: 2),
            padding: const pw.EdgeInsets.all(4),
            decoration: pw.BoxDecoration(border: pw.Border.all(width: 0.3, color: PdfColors.grey500)),
            child: pw.Text('${c.etiqueta}: ${datos[c.clave] ?? '—'}', style: const pw.TextStyle(fontSize: 9)),
          ));
        }
      }
      return out;
    }

    doc.addPage(pw.MultiPage(
      pageFormat: PdfPageFormat.a4,
      margin: const pw.EdgeInsets.fromLTRB(36, 30, 36, 34),
      footer: (c) => pw.Column(children: [
        pieDoc(ConfigEntidadPie(cfg.pieDireccion, cfg.pieEmail, cfg.pieCelular)),
        pw.Text('Página ${c.pageNumber} de ${c.pagesCount}', style: const pw.TextStyle(fontSize: 7.5)),
      ]),
      build: (_) => [
        encabezadoDoc(
          logoEntidad: logoE,
          logoEjecutora: logoX,
          entidad: cfg.nombre.isEmpty ? 'ENTIDAD' : cfg.nombre,
          titulo: titulo,
          subtitulo: cfg.ejecutora.isEmpty ? null : 'Servicio ejecutado por ${cfg.ejecutora}',
        ),
        pw.Row(crossAxisAlignment: pw.CrossAxisAlignment.center, children: [
          pw.Expanded(
            child: pw.Container(
              padding: const pw.EdgeInsets.all(8),
              decoration: pw.BoxDecoration(border: pw.Border.all(width: 1.2, color: anulado ? PdfColors.red : verdeInstitucional)),
              child: pw.Column(crossAxisAlignment: pw.CrossAxisAlignment.start, children: [
                pw.Text('CÓDIGO DEL ACTIVO FIJO', style: const pw.TextStyle(fontSize: 8, color: PdfColors.grey700)),
                pw.Text(t(a['codigo_fmt']), style: pw.TextStyle(fontSize: 22, fontWeight: pw.FontWeight.bold)),
                pw.Text(t(a['descripcion']), style: pw.TextStyle(fontSize: 11, fontWeight: pw.FontWeight.bold)),
                if (anulado)
                  pw.Text('CÓDIGO ANULADO — ${t(a['motivo_anulacion'])}', style: pw.TextStyle(fontSize: 10, fontWeight: pw.FontWeight.bold, color: PdfColors.red)),
              ]),
            ),
          ),
          pw.SizedBox(width: 10),
          pw.BarcodeWidget(barcode: pw.Barcode.qrCode(), data: t(a['codigo_fmt']), width: 70, height: 70),
        ]),
        seccionDoc('Ubicación y clasificación contable'),
        paresDoc([
          ('Edificio', '${a['cod_edif']} · ${a['des_edificio']}'),
          ('Ambiente', '${a['cod_amb']} · ${a['des_ambiente']}'),
          ('Cuenta contable', '${a['cod_cta']} · ${a['descripcion_cuenta']}'),
          ('Auxiliar contable', '${a['cod_aux']} · ${a['des_auxiliar']}'),
          ('Código anterior', t(a['codigo_ant'])),
          ('Situación', t(a['situacion']) == 'EN_ALMACEN' ? 'En almacén de activos fijos' : 'En uso'),
        ]),
        seccionDoc('Características del activo'),
        paresDoc([
          ('Estado', t(a['estado'])),
          ('Cantidad', '$cant'),
          ('Material', t(a['material'])),
          ('Color', t(a['color'])),
          ('Marca', t(a['marca'])),
          ('Serie / N.º', t(a['serie'])),
          ('Dimensiones (alto × ancho × largo)', dim()),
          ('Costo unitario (Bs)', costo == 0 ? '' : money.format(costo)),
          ('Costo total (Bs)', costo == 0 ? '' : money.format(cant * costo)),
          ('Donación', (a['donacion'] as num?) == 1 ? 'Sí' : 'No'),
        ]),
        seccionDoc('Responsable'),
        paresDoc([
          ('Nombre', t(a['des_responsable']).isEmpty ? t(a['resp_ambiente']) : t(a['des_responsable'])),
          ('Cargo', t(a['cargo_responsable'])),
        ]),
        if (tipo != kFichaGeneral) ...seccionesTec(),
        if (t(a['observacion']).isNotEmpty) ...[
          seccionDoc('Observaciones'),
          pw.Text(t(a['observacion']), style: const pw.TextStyle(fontSize: 9)),
        ],
        seccionDoc('Registro fotográfico'),
        pw.Row(children: [for (var i = 0; i < nFotos; i++) fotoCaja(i)]),
        if (fotoSerie != null) ...[
          pw.SizedBox(height: 4),
          pw.Text('Placa o número de serie:', style: const pw.TextStyle(fontSize: 8)),
          pw.SizedBox(height: 90, child: pw.Image(fotoSerie, fit: pw.BoxFit.contain, alignment: pw.Alignment.centerLeft)),
        ],
        pw.SizedBox(height: 6),
        pw.Text(
            'Inventariador: ${t(a['inventariador'])} · Registrado: ${t(a['fecha_registro']).split('T').first} · Modificado: ${t(a['fecha_modificacion']).split('T').first}',
            style: const pw.TextStyle(fontSize: 7.5, color: PdfColors.grey700)),
        pw.SizedBox(height: 14),
        firmasDoc([
          (cfg.nombreInventariador, 'Inventariador'),
          (t(a['des_responsable']).isEmpty ? t(a['resp_ambiente']) : t(a['des_responsable']), 'Responsable del activo'),
          if (tipo != kFichaGeneral) ('', 'Evaluador técnico'),
        ]),
      ],
    ));
    return doc.save();
  }
}
