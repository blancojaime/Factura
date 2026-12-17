import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:excel/excel.dart';
import 'package:intl/intl.dart';
import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';

import '../db/repository.dart';
import '../pdf/acta_visita_pdf.dart';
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
}
