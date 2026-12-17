import 'dart:convert';
import 'dart:typed_data';

import 'package:archive/archive.dart';
import 'package:excel/excel.dart';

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

  /// Lee TODAS las hojas: {NOMBRE_HOJA: filas}. Encabezados normalizados a minúsculas_con_guion_bajo.
  static Map<String, List<Map<String, String>>> leerTodas(Uint8List bytes) {
    final libro = Excel.decodeBytes(normalizar(bytes));
    return {for (final e in libro.tables.entries) e.key.toUpperCase(): _filas(e.value)};
  }

  static List<Map<String, String>> _filas(Sheet hoja) {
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
}
