import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:archive/archive.dart';
import 'package:excel/excel.dart';
import 'package:intl/intl.dart';
import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';

import '../db/app_database.dart';
import '../db/repository.dart';

class ExcelService {
  ExcelService(this._repo);
  final Repository _repo;

  // ───────────────────────── Importación ─────────────────────────

  static String _txt(Data? c) {
    final v = c?.value;
    if (v == null) return '';
    if (v is DoubleCellValue) {
      final d = v.value;
      return d == d.truncateToDouble() ? d.toInt().toString() : d.toString();
    }
    return v.toString().trim();
  }

  static String _norm(String s) => s
      .toLowerCase()
      .replaceAll(RegExp(r'[áà]'), 'a')
      .replaceAll(RegExp(r'[éè]'), 'e')
      .replaceAll(RegExp(r'[íì]'), 'i')
      .replaceAll(RegExp(r'[óò]'), 'o')
      .replaceAll(RegExp(r'[úù]'), 'u')
      .replaceAll(RegExp(r'[^a-z0-9]+'), '_')
      .replaceAll(RegExp(r'^_|_$'), '');

  /// Algunos programas (LibreOffice, Google Sheets, openpyxl) escriben las rutas de las hojas
  /// como absolutas (`/xl/worksheets/sheet1.xml`), lo que la librería `excel` no entiende.
  /// Se reescriben como relativas antes de leer.
  static Uint8List normalizar(Uint8List bytes) {
    try {
      final zip = ZipDecoder().decodeBytes(bytes);
      final rels = zip.findFile('xl/_rels/workbook.xml.rels');
      if (rels == null) return bytes;
      final xml = utf8.decode(rels.content as List<int>);
      if (!xml.contains('Target="/xl/')) return bytes;
      final nuevo = utf8.encode(xml.replaceAll('Target="/xl/', 'Target="'));
      final out = Archive();
      for (final f in zip) {
        if (!f.isFile) continue;
        if (f.name == rels.name) {
          out.addFile(ArchiveFile(f.name, nuevo.length, nuevo));
        } else {
          final c = f.content as List<int>;
          out.addFile(ArchiveFile(f.name, c.length, c));
        }
      }
      return Uint8List.fromList(ZipEncoder().encode(out)!);
    } catch (_) {
      return bytes;
    }
  }

  /// Lee la primera hoja con encabezados en la fila 1 y devuelve filas como mapas
  /// {encabezado_normalizado: texto}. Las filas totalmente vacías se omiten.
  static List<Map<String, String>> leerHoja(Uint8List bytes) {
    final libro = Excel.decodeBytes(normalizar(bytes));
    if (libro.tables.isEmpty) return [];
    final hoja = libro.tables[libro.tables.keys.first]!;
    if (hoja.maxRows == 0) return [];
    final enc = hoja.rows.first.map((c) => _norm(_txt(c))).toList();
    final out = <Map<String, String>>[];
    for (final fila in hoja.rows.skip(1)) {
      final m = <String, String>{};
      for (var i = 0; i < enc.length && i < fila.length; i++) {
        if (enc[i].isNotEmpty) m[enc[i]] = _txt(fila[i]);
      }
      if (m.values.any((v) => v.isNotEmpty)) out.add(m);
    }
    return out;
  }

  static String _pick(Map<String, String> m, List<String> alias) {
    for (final a in alias) {
      final v = m[a];
      if (v != null && v.isNotEmpty) return v;
    }
    return '';
  }

  /// Columnas aceptadas: cod_cta (o codigo), partida, descripcion_partida, cuenta, descripcion_cuenta.
  Future<String> importarCuentas(Uint8List bytes) async {
    final filas = leerHoja(bytes);
    final errores = <String>[];
    final datos = <Fila>[];
    for (var i = 0; i < filas.length; i++) {
      final f = filas[i];
      final cod = _pick(f, ['cod_cta', 'codigo', 'cod', 'codigo_cuenta']);
      final desc = _pick(f, ['descripcion_cuenta', 'descripcion', 'des_cuenta', 'nombre']);
      if (cod.isEmpty || desc.isEmpty) {
        errores.add('Fila ${i + 2}: falta cod_cta o descripcion_cuenta.');
        continue;
      }
      datos.add({
        'cod_cta': cod,
        'partida': _pick(f, ['partida']),
        'descripcion_partida': _pick(f, ['descripcion_partida', 'des_partida']),
        'cuenta': _pick(f, ['cuenta']),
        'descripcion_cuenta': desc,
      });
    }
    final r = await _repo.importarCuentas(datos);
    return _resumen('Cuentas', r.nuevas, r.actualizadas, [...errores, ...r.errores]);
  }

  /// Columnas aceptadas: cod_cta, cod_aux, des_auxiliar.
  Future<String> importarAuxiliares(Uint8List bytes) async {
    final filas = leerHoja(bytes);
    final errores = <String>[];
    final datos = <Fila>[];
    for (var i = 0; i < filas.length; i++) {
      final f = filas[i];
      final cta = _pick(f, ['cod_cta', 'cuenta', 'codigo_cuenta']);
      final aux = _pick(f, ['cod_aux', 'auxiliar', 'codigo_auxiliar']);
      final desc = _pick(f, ['des_auxiliar', 'descripcion', 'descripcion_auxiliar', 'nombre']);
      if (cta.isEmpty || aux.isEmpty || desc.isEmpty) {
        errores.add('Fila ${i + 2}: falta cod_cta, cod_aux o des_auxiliar.');
        continue;
      }
      datos.add({'cod_cta': cta, 'cod_aux': aux, 'des_auxiliar': desc});
    }
    final r = await _repo.importarAuxiliares(datos);
    return _resumen('Auxiliares', r.nuevas, r.actualizadas, [...errores, ...r.errores]);
  }

  static String _resumen(String t, int n, int a, List<String> err) {
    final b = StringBuffer('$t: $n nuevos, $a actualizados.');
    if (err.isNotEmpty) {
      b.write('\n${err.length} filas con error:\n');
      b.write(err.take(8).join('\n'));
      if (err.length > 8) b.write('\n… y ${err.length - 8} más.');
    }
    return b.toString();
  }

  // ───────────────────────── Exportación ─────────────────────────

  static const _colsActivos = [
    'CODIGO_AF', 'COD_EDIF', 'EDIFICIO', 'COD_AMB', 'AMBIENTE', 'COD_CTA', 'CUENTA', 'COD_AUX',
    'AUXILIAR', 'CORRELATIVO', 'CODIGO_ANT', 'DESCRIPCION', 'CANTIDAD', 'ESTADO', 'MATERIAL',
    'MARCA', 'SERIE', 'ALTO', 'ANCHO', 'LARGO', 'COSTO_UNIT', 'COSTO_TOTAL', 'DONACION',
    'RESPONSABLE', 'CARGO', 'FOTO_1', 'FOTO_2', 'FOTO_3', 'FOTO_SERIE', 'OBSERVACION', 'FECHA_REGISTRO',
  ];

  static CellValue _v(Object? o) {
    if (o == null) return TextCellValue('');
    if (o is int) return IntCellValue(o);
    if (o is double) return DoubleCellValue(o);
    return TextCellValue(o.toString());
  }

  void _fila(Sheet s, List<Object?> valores) => s.appendRow(valores.map(_v).toList());

  Future<Excel> construirLibro() async {
    final libro = Excel.createExcel();
    final activos = await _repo.activos();
    final edificios = await _repo.edificios();
    final cuentas = await _repo.cuentas();

    final sA = libro['AUXILIAR'];
    sA.appendRow(_colsActivos.map((c) => TextCellValue(c)).toList());
    for (final a in activos) {
      final cant = (a['cantidad'] as num?) ?? 1;
      final costo = (a['costo_unit'] as num?) ?? 0;
      _fila(sA, [
        a['codigo_af'], a['cod_edif'], a['des_edificio'], a['cod_amb'], a['des_ambiente'],
        a['cod_cta'], a['descripcion_cuenta'], a['cod_aux'], a['des_auxiliar'], a['correlativo'],
        a['codigo_ant'], a['descripcion'], a['cantidad'], a['estado'], a['material'], a['marca'],
        a['serie'], a['alto'], a['ancho'], a['largo'], a['costo_unit'], (cant * costo).toDouble(),
        (a['donacion'] == 1) ? 'SI' : 'NO', a['des_responsable'], a['cargo_responsable'],
        a['foto_1'], a['foto_2'], a['foto_3'], a['foto_serie'], a['observacion'], a['fecha_registro'],
      ]);
    }

    final sE = libro['EDIFICIOS'];
    _fila(sE, ['COD_EDIF', 'DESCRIPCION', 'SECTOR', 'UBICACION_GPS', 'DIRECCION', 'RESPONSABLE', 'CARGO', 'FOTO_1', 'FOTO_ACTA', 'OBSERVACION']);
    final sM = libro['AMBIENTES'];
    _fila(sM, ['COD_EDIF', 'COD_AMB', 'DES_AMBIENTE', 'OBSERVACION']);
    for (final e in edificios) {
      _fila(sE, [e['cod_edif'], e['descripcion'], e['sector'], e['ubicacion_gps'], e['direccion'], e['responsable'], e['cargo'], e['foto_1'], e['foto_acta'], e['observacion']]);
      for (final m in await _repo.ambientes(e['id_edificio'] as int)) {
        _fila(sM, [e['cod_edif'], m['cod_amb'], m['des_ambiente'], m['observacion']]);
      }
    }

    final sC = libro['CUENTAS'];
    _fila(sC, ['COD_CTA', 'PARTIDA', 'DESCRIPCION_PARTIDA', 'CUENTA', 'DESCRIPCION_CUENTA']);
    final sX = libro['AUX_CTA'];
    _fila(sX, ['COD_CTA', 'COD_AUX', 'DES_AUXILIAR']);
    for (final c in cuentas) {
      _fila(sC, [c['cod_cta'], c['partida'], c['descripcion_partida'], c['cuenta'], c['descripcion_cuenta']]);
      for (final x in await _repo.auxiliares(c['id_cta'] as int)) {
        _fila(sX, [c['cod_cta'], x['cod_aux'], x['des_auxiliar']]);
      }
    }
    libro.delete('Sheet1');
    libro.setDefaultSheet('AUXILIAR');
    return libro;
  }

  Future<Directory> _salida() async {
    final base = await getTemporaryDirectory();
    final d = Directory(p.join(base.path, 'exportaciones'));
    if (!await d.exists()) await d.create(recursive: true);
    return d;
  }

  static String _sello() => DateFormat('yyyyMMdd_HHmm').format(DateTime.now());

  Future<File> exportarExcel() async {
    final libro = await construirLibro();
    final bytes = libro.save();
    if (bytes == null) throw Exception('No se pudo generar el archivo Excel.');
    final f = File(p.join((await _salida()).path, 'SPEC-AF_inventario_${_sello()}.xlsx'));
    return f.writeAsBytes(bytes, flush: true);
  }

  /// ZIP con el Excel y la carpeta `fotos/` (solo las fotos referenciadas).
  Future<File> exportarZip() async {
    final libro = await construirLibro();
    final bytes = libro.save();
    if (bytes == null) throw Exception('No se pudo generar el archivo Excel.');
    final zip = Archive();
    zip.addFile(ArchiveFile('inventario.xlsx', bytes.length, bytes));

    final rutas = <String>{};
    for (final a in await _repo.activos()) {
      for (final k in ['foto_1', 'foto_2', 'foto_3', 'foto_serie']) {
        final r = a[k] as String?;
        if (r != null && r.isNotEmpty) rutas.add(r);
      }
    }
    for (final e in await _repo.edificios()) {
      for (final k in ['foto_1', 'foto_acta']) {
        final r = e[k] as String?;
        if (r != null && r.isNotEmpty) rutas.add(r);
      }
    }
    final base = (await AppDatabase.instance.docsDir()).path;
    for (final r in rutas) {
      final f = File(p.join(base, r));
      if (await f.exists()) {
        final b = await f.readAsBytes();
        zip.addFile(ArchiveFile(r.replaceAll('\\', '/'), b.length, b));
      }
    }
    final out = ZipEncoder().encode(zip);
    if (out == null) throw Exception('No se pudo generar el ZIP.');
    final f = File(p.join((await _salida()).path, 'SPEC-AF_inventario_${_sello()}.zip'));
    return f.writeAsBytes(out, flush: true);
  }
}
