import 'dart:typed_data';

import 'package:intl/intl.dart';
import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;

import '../db/almacen_repository.dart';
import '../db/repository.dart';
import '../models/entidad.dart';
import 'pdf_comun.dart';

/// Formularios de la Unidad de Activos Fijos (formatos basados en el marco NB-SABS / RE-SABS:
/// informe y acta de conformidad, ingreso de activos fijos, y entrega/asignación a la unidad solicitante).
/// Cada entidad puede exigir su propio formato: aquí se entrega un modelo funcional y completo.
class AlmacenPdf {
  static final _money = NumberFormat('#,##0.00', 'es');

  static Future<Uint8List> generar(Fila doc, List<Fila> items, ConfigEntidad cfg) async {
    final tipo = doc['tipo'] as String;
    final d = AlmacenRepository.datosDe(doc);
    final fecha = DateTime.parse(doc['fecha'] as String);
    final fuentes = await FuentesPdf.cargar();
    final logoE = await cargarLogo(cfg.logo);
    final logoX = await cargarLogo(cfg.logoEjecutora);
    final entidad = cfg.nombre.isEmpty ? 'LA ENTIDAD' : cfg.nombre;
    String s(Object? o) => (o ?? '').toString();
    final nroDoc = numeroDoc(doc);
    final pdf = pw.Document(theme: fuentes.tema, title: '${nombreDoc(tipo)} $nroDoc', author: entidad);

    final (String titulo, String subtitulo) = switch (tipo) {
      kDocActaProv => ('ACTA DE CONFORMIDAD DE ENTREGA DE ACTIVOS FIJOS', 'Recepción de bienes del proveedor'),
      kDocIngreso => ('FORMULARIO DE INGRESO A ALMACÉN DE ACTIVOS FIJOS', 'Ingreso de activos fijos nuevos'),
      kDocSalida => ('FORMULARIO DE SALIDA DE ALMACÉN DE ACTIVOS FIJOS', 'Entrega a unidad solicitante'),
      _ => ('ACTA DE CONFORMIDAD DE ENTREGA DE ACTIVOS FIJOS', 'A la unidad solicitante'),
    };

    final total = items.fold<double>(0, (a, i) => a + ((i['costo_unit'] as num?) ?? 0).toDouble() * ((i['cantidad'] as num?) ?? 1).toDouble());
    final nUnid = items.fold<int>(0, (a, i) => a + ((i['cantidad'] as num?)?.toInt() ?? 1));

    pw.Widget tabla() {
      if (tipo == kDocActaProv) {
        return pw.Table(
          border: pw.TableBorder.all(width: 0.4),
          columnWidths: const {0: pw.FixedColumnWidth(22), 1: pw.FlexColumnWidth(3.6), 2: pw.FlexColumnWidth(2), 3: pw.FixedColumnWidth(34), 4: pw.FlexColumnWidth(1.2), 5: pw.FlexColumnWidth(1.3)},
          children: [
            pw.TableRow(children: [thDoc('N.º'), thDoc('DESCRIPCIÓN / AUXILIAR'), thDoc('MARCA / MODELO'), thDoc('CANT.'), thDoc('P. UNIT. (Bs)'), thDoc('TOTAL (Bs)')]),
            for (var i = 0; i < items.length; i++)
              pw.TableRow(children: [
                tdDoc('${i + 1}', centro: true),
                tdDoc('${s(items[i]['cod_nuevo']).isEmpty ? '' : 'Código ${items[i]['cod_nuevo']}\n'}${items[i]['descripcion']}\n${items[i]['cod_cta'] ?? ''}${items[i]['cod_aux'] ?? ''} ${items[i]['des_auxiliar'] ?? ''}'),
                tdDoc([items[i]['marca'], items[i]['modelo']].where((x) => s(x).isNotEmpty).join(' / ')),
                tdDoc('${items[i]['cantidad']}', centro: true),
                tdDoc(_money.format((items[i]['costo_unit'] as num?) ?? 0)),
                tdDoc(_money.format(((items[i]['costo_unit'] as num?) ?? 0) * ((items[i]['cantidad'] as num?) ?? 1))),
              ]),
            pw.TableRow(children: [tdDoc(''), tdDoc('TOTAL', negrita: true), tdDoc(''), tdDoc('$nUnid', centro: true, negrita: true), tdDoc(''), tdDoc(_money.format(total), negrita: true)]),
          ],
        );
      }
      final conCambio = tipo == kDocSalida || tipo == kDocActaUnidad;
      return pw.Table(
        border: pw.TableBorder.all(width: 0.4),
        columnWidths: conCambio
            ? const {0: pw.FixedColumnWidth(22), 1: pw.FlexColumnWidth(1.6), 2: pw.FlexColumnWidth(1.6), 3: pw.FlexColumnWidth(3), 4: pw.FlexColumnWidth(1.6), 5: pw.FlexColumnWidth(1.1)}
            : const {0: pw.FixedColumnWidth(22), 1: pw.FlexColumnWidth(1.9), 2: pw.FlexColumnWidth(3.2), 3: pw.FlexColumnWidth(2), 4: pw.FlexColumnWidth(1.1), 5: pw.FlexColumnWidth(1.1)},
        children: [
          pw.TableRow(
              children: conCambio
                  ? [thDoc('N.º'), thDoc('CÓDIGO EN ALMACÉN'), thDoc('CÓDIGO ASIGNADO'), thDoc('DESCRIPCIÓN'), thDoc('MARCA / SERIE'), thDoc('COSTO (Bs)')]
                  : [thDoc('N.º'), thDoc('CÓDIGO ACTIVO FIJO'), thDoc('DESCRIPCIÓN'), thDoc('AUXILIAR'), thDoc('MARCA / MODELO'), thDoc('COSTO (Bs)')]),
          for (var i = 0; i < items.length; i++)
            pw.TableRow(
                children: conCambio
                    ? [
                        tdDoc('${i + 1}', centro: true),
                        tdDoc(s(items[i]['cod_anterior']), negrita: true),
                        tdDoc(s(items[i]['cod_nuevo']), negrita: true),
                        tdDoc(s(items[i]['descripcion'])),
                        tdDoc([items[i]['marca'], items[i]['serie']].where((x) => s(x).isNotEmpty).join(' / ')),
                        tdDoc(_money.format((items[i]['costo_unit'] as num?) ?? 0)),
                      ]
                    : [
                        tdDoc('${i + 1}', centro: true),
                        tdDoc(s(items[i]['cod_nuevo']), negrita: true),
                        tdDoc(s(items[i]['descripcion'])),
                        tdDoc('${items[i]['des_auxiliar'] ?? ''}'),
                        tdDoc([items[i]['marca'], items[i]['modelo']].where((x) => s(x).isNotEmpty).join(' / ')),
                        tdDoc(_money.format((items[i]['costo_unit'] as num?) ?? 0)),
                      ]),
          pw.TableRow(children: [tdDoc(''), tdDoc('TOTAL', negrita: true), tdDoc('${items.length} activos'), tdDoc(''), tdDoc(''), tdDoc(_money.format(total), negrita: true)]),
        ],
      );
    }

    final cabecera = switch (tipo) {
      kDocActaProv => [
          ('Proveedor', s(d['proveedor'])),
          ('NIT', s(d['nit'])),
          ('Documento de respaldo', '${s(d['doc_tipo'])} ${s(d['doc_numero'])}'.trim()),
          ('Unidad solicitante', s(d['unidad_solicitante'])),
          ('Lugar de recepción', s(d['lugar'])),
          ('Fecha de recepción', fechaLarga(fecha)),
        ],
      kDocIngreso => [
          ('Acta de conformidad', s(d['acta_numero'])),
          ('Proveedor', s(d['proveedor'])),
          ('Documento de respaldo', s(d['doc_respaldo'])),
          ('Unidad solicitante', s(d['unidad_solicitante'])),
          ('Ubicación de ingreso', s(d['ubicacion'])),
          ('Fecha de ingreso', fechaLarga(fecha)),
        ],
      _ => [
          ('Unidad solicitante', s(d['unidad_solicitante'])),
          ('Recibe', '${s(d['receptor'])}${s(d['cargo_receptor']).isEmpty ? '' : ' (${s(d['cargo_receptor'])})'}'),
          ('Destino (edificio)', s(d['destino_edificio'])),
          ('Destino (ambiente)', s(d['destino_ambiente'])),
          ('Solicitud / memorándum', s(d['solicitud'])),
          ('Fecha de entrega', fechaLarga(fecha)),
        ],
    };

    String texto() => switch (tipo) {
          kDocActaProv =>
            'En ${s(d['lugar']).isEmpty ? 'las instalaciones de $entidad' : s(d['lugar'])}, a ${fechaLarga(fecha)}, la Comisión de Recepción de $entidad, '
                'en cumplimiento del documento de respaldo (${s(d['doc_tipo'])} ${s(d['doc_numero'])}), verificó la entrega por parte del proveedor '
                '${s(d['proveedor'])}${s(d['nit']).isEmpty ? '' : ' (NIT ${s(d['nit'])})'} de los activos fijos detallados a continuación, constatando que '
                'cumplen con las especificaciones técnicas, cantidades y condiciones requeridas${d['activos_codificados'] == true ? ', habiendo completado su inventariación, codificación y ficha técnica con fotografías' : ''}. Se emite la presente ACTA DE CONFORMIDAD, '
                'que habilita el ingreso de los bienes al almacén de activos fijos y el trámite de pago correspondiente.',
          kDocIngreso =>
            'La ${cfg.unidadAf} de $entidad deja constancia del INGRESO al almacén de activos fijos de los bienes detallados, recibidos con '
                'Acta de Conformidad ${s(d['acta_numero'])}. Cada activo fue codificado con el código único que se detalla y se encuentra en estado NUEVO.',
          kDocSalida =>
            'La ${cfg.unidadAf} de $entidad registra la SALIDA del almacén de activos fijos de los bienes detallados, '
                'a requerimiento de la unidad solicitante ${s(d['unidad_solicitante'])}. Los activos fueron codificados según su ubicación de destino.',
          _ =>
            'En ${fechaLarga(fecha)}, la ${cfg.unidadAf} de $entidad hace entrega a ${s(d['receptor'])} de la unidad solicitante ${s(d['unidad_solicitante'])} '
                'de los activos fijos detallados, que son recibidos en conformidad y en estado NUEVO. El servidor público que recibe asume la custodia '
                'y responsabilidad de los bienes, comprometiéndose a conservarlos, utilizarlos para el fin institucional y comunicar cualquier traslado, '
                'daño o pérdida a la Unidad de Activos Fijos, conforme a la normativa vigente de administración de bienes.',
        };

    final firmas = switch (tipo) {
      kDocActaProv => [
          (s(d['entrega_nombre']), 'Proveedor\n${s(d['entrega_ci']).isEmpty ? '' : 'C.I. ${s(d['entrega_ci'])}'}'),
          for (final c in (d['comision'] as List? ?? const []).take(2)) (s((c as Map)['nombre']), s(c['cargo']).isEmpty ? 'Comisión de recepción' : s(c['cargo'])),
          (cfg.jefeUnidadAf, cfg.cargoJefeUnidadAf),
        ],
      kDocIngreso => [
          (cfg.jefeUnidadAf, cfg.cargoJefeUnidadAf),
          ('', 'Responsable de almacén'),
          ('', 'Vo.Bo. Jefe de la unidad'),
        ],
      kDocSalida => [
          (s(d['entrega_nombre']), s(d['entrega_cargo']).isEmpty ? 'Entrega (Activos Fijos)' : s(d['entrega_cargo'])),
          (s(d['receptor']), s(d['cargo_receptor']).isEmpty ? 'Recibe (unidad solicitante)' : s(d['cargo_receptor'])),
          (cfg.jefeUnidadAf, cfg.cargoJefeUnidadAf),
        ],
      _ => [
          (s(d['entrega_nombre']).isEmpty ? cfg.jefeUnidadAf : s(d['entrega_nombre']), s(d['entrega_cargo']).isEmpty ? cfg.cargoJefeUnidadAf : s(d['entrega_cargo'])),
          (s(d['receptor']), s(d['cargo_receptor']).isEmpty ? 'Recibe conforme' : s(d['cargo_receptor'])),
        ],
    };

    pdf.addPage(pw.MultiPage(
      pageFormat: PdfPageFormat.a4,
      margin: const pw.EdgeInsets.fromLTRB(40, 32, 40, 36),
      footer: (c) => pw.Column(children: [
        pieDoc(ConfigEntidadPie(cfg.pieDireccion, cfg.pieEmail, cfg.pieCelular)),
        pw.Text('Página ${c.pageNumber} de ${c.pagesCount}', style: const pw.TextStyle(fontSize: 7.5)),
      ]),
      build: (_) => [
        encabezadoDoc(
            logoEntidad: logoE, logoEjecutora: logoX, entidad: entidad, titulo: titulo, subtitulo: '${cfg.unidadAf} · $subtitulo', numero: 'N.º $nroDoc'),
        paresDoc(cabecera),
        pw.SizedBox(height: 8),
        pw.Text(texto(), textAlign: pw.TextAlign.justify, style: const pw.TextStyle(fontSize: 9.5, lineSpacing: 2.5)),
        pw.SizedBox(height: 8),
        tabla(),
        if (s(d['observaciones']).isNotEmpty) ...[
          seccionDoc('Observaciones'),
          pw.Text(s(d['observaciones']), style: const pw.TextStyle(fontSize: 9)),
        ],
        pw.SizedBox(height: 26),
        firmasDoc(firmas, alto: 70),
      ],
    ));
    return pdf.save();
  }
}

/// Kardex por auxiliar contable de la Unidad de Activos Fijos: ingresos, salidas y saldo (cantidad y valor).
class KardexPdf {
  static final _money = NumberFormat('#,##0.00', 'es');
  static final _fecha = DateFormat('dd/MM/yyyy');

  static Future<Uint8List> generar(List<KardexAux> kardex, ConfigEntidad cfg) async {
    final fuentes = await FuentesPdf.cargar();
    final logoE = await cargarLogo(cfg.logo);
    final logoX = await cargarLogo(cfg.logoEjecutora);
    final entidad = cfg.nombre.isEmpty ? 'LA ENTIDAD' : cfg.nombre;
    final pdf = pw.Document(theme: fuentes.tema, title: 'Kardex de activos fijos por auxiliar contable', author: entidad);
    final hoy = DateTime.now();
    pdf.addPage(pw.MultiPage(
      pageFormat: PdfPageFormat.a4.landscape,
      margin: const pw.EdgeInsets.fromLTRB(32, 28, 32, 32),
      footer: (c) => pw.Text('Página ${c.pageNumber} de ${c.pagesCount}', style: const pw.TextStyle(fontSize: 7.5)),
      build: (_) => [
        encabezadoDoc(
            logoEntidad: logoE,
            logoEjecutora: logoX,
            entidad: entidad,
            titulo: 'KARDEX DE ACTIVOS FIJOS POR AUXILIAR CONTABLE',
            subtitulo: '${cfg.unidadAf} · Emitido el ${fechaLarga(hoy)}'),
        if (kardex.isEmpty) pw.Text('Aún no hay movimientos de almacén (ingresos o salidas).', style: const pw.TextStyle(fontSize: 10)),
        for (final k in kardex) ...[
          seccionDoc('Auxiliar contable ${k.codigoContable} · ${k.desAux}   (cuenta ${k.codCta} ${k.desCuenta})'),
          pw.Table(
            border: pw.TableBorder.all(width: 0.4),
            columnWidths: const {
              0: pw.FixedColumnWidth(48), 1: pw.FixedColumnWidth(62), 2: pw.FlexColumnWidth(2.2), 3: pw.FlexColumnWidth(2.6),
              4: pw.FixedColumnWidth(34), 5: pw.FixedColumnWidth(34), 6: pw.FixedColumnWidth(36),
              7: pw.FixedColumnWidth(54), 8: pw.FixedColumnWidth(54), 9: pw.FixedColumnWidth(58),
            },
            children: [
              pw.TableRow(children: [
                thDoc('FECHA'), thDoc('DOCUMENTO'), thDoc('DETALLE'), thDoc('CÓDIGOS DE ACTIVO'),
                thDoc('ENTRA'), thDoc('SALE'), thDoc('SALDO'), thDoc('ENTRADA Bs'), thDoc('SALIDA Bs'), thDoc('SALDO Bs'),
              ]),
              for (final m in k.movs)
                pw.TableRow(children: [
                  tdDoc(_fecha.format(m.fecha)),
                  tdDoc(m.documento, negrita: true),
                  tdDoc(m.detalle),
                  tdDoc(m.codigos.join(', ')),
                  tdDoc(m.esIngreso ? '${m.cantidad}' : '', centro: true),
                  tdDoc(m.esIngreso ? '' : '${m.cantidad}', centro: true),
                  tdDoc('${m.saldoCant}', centro: true, negrita: true),
                  tdDoc(m.esIngreso ? _money.format(m.valor) : ''),
                  tdDoc(m.esIngreso ? '' : _money.format(m.valor)),
                  tdDoc(_money.format(m.saldoValor), negrita: true),
                ]),
              pw.TableRow(children: [
                tdDoc(''), tdDoc(''), tdDoc('TOTALES', negrita: true), tdDoc(''),
                tdDoc('${k.entradas}', centro: true, negrita: true), tdDoc('${k.salidas}', centro: true, negrita: true),
                tdDoc('${k.saldo}', centro: true, negrita: true), tdDoc(''), tdDoc(''), tdDoc(_money.format(k.saldoValor), negrita: true),
              ]),
            ],
          ),
          pw.SizedBox(height: 10),
        ],
        pw.SizedBox(height: 24),
        firmasDoc([(cfg.jefeUnidadAf, cfg.cargoJefeUnidadAf), ('', 'Responsable de almacén')], alto: 60),
      ],
    ));
    return pdf.save();
  }
}
