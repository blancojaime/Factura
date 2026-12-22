import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:excel/excel.dart';
import 'package:intl/intl.dart';
import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';

import '../db/repository.dart';
import '../db/almacen_repository.dart';
import '../pdf/acta_visita_pdf.dart';
import '../pdf/almacen_pdf.dart';
import '../pdf/ficha_activo_pdf.dart';
import '../pdf/reporte_anulados_pdf.dart';
import '../pdf/etiquetas_pdf.dart';
import '../pdf/reporte_asignacion.dart';

/// Genera los PDF/Excel de salida y los deja en una carpeta temporal lista para compartir.
class ReportesService {
  ReportesService(this._repo);
  final Repository _repo;

  Future<File> _guardar(String nombre, List<int> bytes) async {
    final base = await getTemporaryDirectory();
    final d = Directory(p.join(base.path, 'exportaciones'));
    if (!await d.exists()) await d.create(recursive: true);
    return File(p.join(d.path, nombre)).writeAsBytes(bytes, flush: true);
  }

  static String _sello() => DateFormat('yyyyMMdd_HHmm').format(DateTime.now());
  static String _limpio(String s) => s.replaceAll(RegExp(r'[^A-Za-z0-9]+'), '_');

  /// Hoja de stickers para los activos [ids] (se respeta el orden por código).
  Future<File> etiquetas(List<int> ids, {int posicionInicial = 0}) async {
    final activos = await _repo.activosPorIds(ids);
    final cfg = await _repo.getEntidad();
    final bytes = await EtiquetasPdf.generar(activos, cfg, posicionInicial: posicionInicial);
    return _guardar('ETIQUETAS_${_sello()}.pdf', bytes);
  }

  Future<List<({String nombre, List<Fila> filas})>> _datosAsignacion(List<int> idsEdificio) async {
    final edificios = await _repo.edificios();
    return [
      for (final e in edificios)
        if (idsEdificio.contains(e['id_edificio']))
          (nombre: e['descripcion'].toString(), filas: await _repo.asignacionFilas(e['id_edificio'] as int)),
    ];
  }

  Future<File> asignacionPdf(List<int> idsEdificio) async {
    final cfg = await _repo.getEntidad();
    final bytes = await ReporteAsignacionPdf.generar(await _datosAsignacion(idsEdificio), cfg);
    return _guardar('REPORTE_ASIGNACION_${_sello()}.pdf', bytes);
  }

  Future<File> asignacionExcel(List<int> idsEdificio) async {
    final cfg = await _repo.getEntidad();
    final libro = Excel.createExcel();
    final verde = CellStyle(bold: true, backgroundColorHex: ExcelColor.fromHexString('#90D870'));
    final claro = CellStyle(bold: true, backgroundColorHex: ExcelColor.fromHexString('#DCEFD3'));
    final titulo = cfg.sigla.isEmpty ? cfg.nombre.toUpperCase() : '${cfg.nombre.toUpperCase()} - ${cfg.sigla.toUpperCase()}';
    final usados = <String>{};
    for (final e in await _datosAsignacion(idsEdificio)) {
      var nombre = _limpio(e.nombre).replaceAll('_', ' ').trim();
      if (nombre.length > 28) nombre = nombre.substring(0, 28);
      while (!usados.add(nombre)) {
        nombre = '${nombre.substring(0, nombre.length > 25 ? 25 : nombre.length)} ${usados.length}';
      }
      final s = libro[nombre];
      final rep = ReporteAsignacion.construir(e.filas);
      s.appendRow([TextCellValue(titulo)]);
      s.appendRow([TextCellValue('ASIGNACIÓN DE ACTIVOS FIJOS DEL PROCESO DE INVENTARIACIÓN Y CODIFICACIÓN DE ACTIVOS FIJOS DE ${e.nombre.toUpperCase()}')]);
      s.cell(CellIndex.indexByColumnRow(columnIndex: 0, rowIndex: 0)).cellStyle = verde;
      s.cell(CellIndex.indexByColumnRow(columnIndex: 0, rowIndex: 1)).cellStyle = verde;
      s.appendRow([TextCellValue('DES. EDIFICIO'), TextCellValue(e.nombre.toUpperCase())]);
      s.appendRow([TextCellValue('')]);
      s.appendRow([TextCellValue('DES AMBIENTE'), TextCellValue('DES AUXILIAR'), ...rep.estados.map((x) => TextCellValue(x)), TextCellValue('Total general')]);
      for (final f in rep.filas) {
        s.appendRow([
          TextCellValue(f.ambiente),
          TextCellValue(f.auxiliar ?? ''),
          for (final x in rep.estados) (f.porEstado[x] ?? 0) == 0 ? TextCellValue('') : IntCellValue(f.porEstado[x]!),
          IntCellValue(f.total),
        ]);
        if (f.subtotal || f.general) {
          final r = s.maxRows - 1;
          for (var c = 0; c < rep.estados.length + 3; c++) {
            s.cell(CellIndex.indexByColumnRow(columnIndex: c, rowIndex: r)).cellStyle = claro;
          }
        }
      }
      s.setColumnWidth(0, 32);
      s.setColumnWidth(1, 36);
    }
    libro.delete('Sheet1');
    final bytes = libro.save();
    if (bytes == null) throw Exception('No se pudo generar el Excel.');
    return _guardar('REPORTE_ASIGNACION_${_sello()}.xlsx', bytes);
  }

  Future<List<Firmante>> firmantesIniciales(int idEdificio) async {
    final acta = await _repo.ultimaActa(idEdificio);
    if (acta != null && (acta['firmantes'] as String?)?.isNotEmpty == true) {
      return [for (final j in jsonDecode(acta['firmantes'] as String) as List) Firmante.fromJson(j as Map<String, dynamic>)];
    }
    final e = (await _repo.edificios()).firstWhere((x) => x['id_edificio'] == idEdificio);
    final ent = await _repo.getEntidad();
    return [
      if ((e['responsable'] as String?)?.isNotEmpty == true) Firmante(e['responsable'] as String, (e['cargo'] as String?) ?? ''),
      if (ent.nombreInventariador.isNotEmpty) Firmante(ent.nombreInventariador, 'Inventariador'),
    ];
  }

  Future<File> actaPdf(int idEdificio, {DateTime? fecha, required List<Firmante> firmantes}) async {
    final e = (await _repo.edificios()).firstWhere((x) => x['id_edificio'] == idEdificio);
    final cfg = await _repo.getEntidad();
    final Uint8List bytes = await ActaVisitaPdf.generar(
      cfg: cfg,
      edificio: e['descripcion'].toString(),
      sectorTipo: e['sector']?.toString(),
      fecha: fecha,
      ambientes: await _repo.ambientesResumen(idEdificio),
      firmantes: firmantes.where((f) => f.nombre.isNotEmpty || f.cargo.isNotEmpty).toList(),
    );
    if (fecha != null) {
      await _repo.guardarActa(idEdificio, fecha, jsonEncode(firmantes.map((f) => f.toJson()).toList()));
    }
    return _guardar('ACTA_VISITA_${e['cod_edif']}_${_sello()}.pdf', bytes);
  }

  /// Ficha individual del activo (general, vehículo con revalúo técnico o inmueble con avalúo técnico).
  Future<File> fichaActivoPdf(int idActivo) async {
    final a = await _repo.activo(idActivo);
    if (a == null) throw StateError('El activo no existe.');
    final cfg = await _repo.getEntidad();
    final bytes = await FichaActivoPdf.generar(a, cfg);
    final tipo = (a['tipo_ficha'] as String?) ?? 'GENERAL';
    return _guardar('FICHA_${tipo}_${_limpio(a['codigo_af'].toString())}_${_sello()}.pdf', bytes);
  }

  Future<String> _textoFiltro(int? idEdificio, int? idAmbiente) async {
    if (idEdificio == null) return 'Todos los edificios';
    final e = (await _repo.edificios()).firstWhere((x) => x['id_edificio'] == idEdificio);
    var t = '${e['cod_edif']} · ${e['descripcion']}';
    if (idAmbiente != null) {
      final m = (await _repo.ambientes(idEdificio)).firstWhere((x) => x['id_ambiente'] == idAmbiente);
      t += ' / ${m['cod_amb']} · ${m['descripcion']}';
    }
    return t;
  }

  Future<File> anuladosPdf({int? idEdificio, int? idAmbiente}) async {
    final cfg = await _repo.getEntidad();
    final lista = await _repo.anulados(idEdificio: idEdificio, idAmbiente: idAmbiente);
    final bytes = await ReporteAnuladosPdf.generar(lista, cfg, filtroTexto: await _textoFiltro(idEdificio, idAmbiente));
    return _guardar('REPORTE_ANULADOS_${_sello()}.pdf', bytes);
  }

  Future<File> anuladosExcel({int? idEdificio, int? idAmbiente}) async {
    final lista = await _repo.anulados(idEdificio: idEdificio, idAmbiente: idAmbiente);
    final libro = Excel.createExcel();
    final h = libro['ANULADOS'];
    libro.delete('Sheet1');
    final cab = CellStyle(bold: true, backgroundColorHex: ExcelColor.fromHexString('#90D870'));
    const titulos = ['EDIFICIO', 'AMBIENTE', 'CÓDIGO', 'DESCRIPCIÓN', 'MOTIVO', 'FECHA', 'ANULADO POR'];
    for (var c = 0; c < titulos.length; c++) {
      final cell = h.cell(CellIndex.indexByColumnRow(columnIndex: c, rowIndex: 0));
      cell.value = TextCellValue(titulos[c]);
      cell.cellStyle = cab;
    }
    for (var r = 0; r < lista.length; r++) {
      final a = lista[r];
      final v = [
        '${a['cod_edif']} · ${a['des_edificio']}',
        '${a['cod_amb']} · ${a['des_ambiente']}',
        (a['codigo_fmt'] ?? a['codigo_af']).toString(),
        (a['descripcion'] ?? '').toString(),
        (a['motivo_anulacion'] ?? '').toString(),
        (a['fecha_anulacion'] ?? '').toString().split('T').first,
        (a['anulado_por'] ?? '').toString(),
      ];
      for (var c = 0; c < v.length; c++) {
        h.cell(CellIndex.indexByColumnRow(columnIndex: c, rowIndex: r + 1)).value = TextCellValue(v[c]);
      }
    }
    return _guardar('REPORTE_ANULADOS_${_sello()}.xlsx', libro.encode()!);
  }

  /// Kardex de activos fijos por auxiliar contable (todos o uno).
  Future<File> kardexPdf(List<KardexAux> kardex) async {
    final cfg = await _repo.getEntidad();
    final bytes = await KardexPdf.generar(kardex, cfg);
    return _guardar('KARDEX_AUX_CONTABLE_${_sello()}.pdf', bytes);
  }

  /// PDF de cualquiera de los cuatro formularios de la Unidad de Activos Fijos.
  Future<File> almacenPdf(Fila doc, List<Fila> items) async {
    final cfg = await _repo.getEntidad();
    final bytes = await AlmacenPdf.generar(doc, items, cfg);
    return _guardar('${prefijoDoc(doc['tipo'] as String)}_${(doc['numero'] as num).toInt().toString().padLeft(4, '0')}_${doc['gestion']}_${_sello()}.pdf', bytes);
  }
}
