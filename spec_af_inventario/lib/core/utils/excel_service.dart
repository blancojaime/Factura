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
      final estilos = zip.findFile('xl/styles.xml');
      final xmlEstilos = estilos == null ? '' : utf8.decode(estilos.content as List<int>);
      // Algunos generadores (p. ej. SheetJS) escriben formatos numéricos con id < 164 que la librería rechaza.
      final fmtRaro = RegExp(r'<numFmts[^>]*>[\s\S]*?</numFmts>').hasMatch(xmlEstilos);
      if (!xml.contains('Target="/xl/') && !fmtRaro) return bytes;
      final nuevo = utf8.encode(xml.replaceAll('Target="/xl/', 'Target="'));
      final nuevoEstilos = utf8.encode(xmlEstilos.replaceAll(RegExp(r'<numFmts[^>]*>[\s\S]*?</numFmts>'), ''));
      final out = Archive();
      for (final f in zip) {
        if (!f.isFile) continue;
        if (f.name == rels.name) {
          out.addFile(ArchiveFile(f.name, nuevo.length, nuevo));
        } else if (fmtRaro && estilos != null && f.name == estilos.name) {
          out.addFile(ArchiveFile(f.name, nuevoEstilos.length, nuevoEstilos));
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

  static List<Fila> _filasCuentas(List<Map<String, String>> filas, List<String> errores) {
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
        'tipo_ficha': _pick(f, ['tipo_ficha', 'tipo']),
      });
    }
    return datos;
  }

  static List<Fila> _filasAuxiliares(List<Map<String, String>> filas, List<String> errores) {
    final datos = <Fila>[];
    for (var i = 0; i < filas.length; i++) {
      final f = filas[i];
      final cta = _pick(f, ['cod_cta', 'cuenta', 'codigo_cuenta']);
      final aux = _pick(f, ['cod_aux', 'auxiliar', 'codigo_auxiliar']); // opcional: si falta, se asigna el siguiente
      final desc = _pick(f, ['des_auxiliar', 'descripcion', 'descripcion_auxiliar', 'nombre']);
      if (cta.isEmpty || desc.isEmpty) {
        errores.add('Fila ${i + 2}: falta cod_cta o des_auxiliar.');
        continue;
      }
      datos.add({'cod_cta': cta, 'cod_aux': aux, 'des_auxiliar': desc, 'tipo_ficha': _pick(f, ['tipo_ficha', 'tipo'])});
    }
    return datos;
  }

  /// Columnas aceptadas: cod_cta (o codigo), partida, descripcion_partida, cuenta, descripcion_cuenta, tipo_ficha.
  Future<String> importarCuentas(Uint8List bytes) async {
    final errores = <String>[];
    final datos = _filasCuentas(leerHoja(bytes), errores);
    final r = await _repo.importarCuentas(datos);
    return _resumen('Cuentas', r.nuevas, r.actualizadas, [...errores, ...r.errores]);
  }

  /// Columnas aceptadas: cod_cta, cod_aux (opcional), des_auxiliar, tipo_ficha (opcional).
  Future<String> importarAuxiliares(Uint8List bytes) async {
    final errores = <String>[];
    final datos = _filasAuxiliares(leerHoja(bytes), errores);
    final r = await _repo.importarAuxiliares(datos);
    return _resumen('Auxiliares', r.nuevas, r.actualizadas, [...errores, ...r.errores]);
  }

  /// Importa un libro con el plan de cuentas Y los auxiliares (hojas PLAN_DE_CUENTAS y AUXILIARES,
  /// o cualquier hoja: se reconoce por sus encabezados). Procesa primero las cuentas.
  Future<String> importarCatalogo(Uint8List bytes) async {
    final hojas = leerTodas(bytes);
    final cuentas = <Map<String, String>>[];
    final auxiliares = <Map<String, String>>[];
    for (final e in hojas.entries) {
      if (e.value.isEmpty || e.key.startsWith('INSTRUCC')) continue;
      final cols = e.value.first.keys.toSet();
      final esAux = e.key.contains('AUX') || cols.contains('des_auxiliar') || cols.contains('cod_aux');
      (esAux ? auxiliares : cuentas).addAll(e.value);
    }
    if (cuentas.isEmpty && auxiliares.isEmpty) {
      throw Exception('El libro no tiene filas. Use la plantilla (hojas PLAN_DE_CUENTAS y AUXILIARES).');
    }
    final partes = <String>[];
    if (cuentas.isNotEmpty) {
      final err = <String>[];
      final r = await _repo.importarCuentas(_filasCuentas(cuentas, err));
      partes.add(_resumen('Cuentas', r.nuevas, r.actualizadas, [...err, ...r.errores]));
    }
    if (auxiliares.isNotEmpty) {
      final err = <String>[];
      final r = await _repo.importarAuxiliares(_filasAuxiliares(auxiliares, err));
      partes.add(_resumen('Auxiliares', r.nuevas, r.actualizadas, [...err, ...r.errores]));
    }
    return partes.join('\n\n');
  }

  // ───────────────────────── Plantilla y exportación del catálogo ─────────────────────────

  static void _fila(Sheet s, List<String> v) => s.appendRow(v.map((e) => TextCellValue(e)).toList());

  /// Plantilla con la estructura exacta para importar el plan de cuentas y los auxiliares
  /// (los auxiliares se relacionan con su cuenta por COD_CTA), con ejemplos e instrucciones.
  static Uint8List plantillaCatalogo() {
    final x = Excel.createExcel();
    final c = x['PLAN_DE_CUENTAS'];
    _fila(c, ['COD_CTA', 'PARTIDA', 'DESCRIPCION_PARTIDA', 'CUENTA', 'DESCRIPCION_CUENTA', 'TIPO_FICHA']);
    for (final f in const [
      ['01', '43100', 'MUEBLES Y ENSERES', '1.2.3.01', 'MUEBLES Y ENSERES DE OFICINA', 'GENERAL'],
      ['02', '43200', 'EQUIPO DE OFICINA', '1.2.3.02', 'EQUIPO DE OFICINA Y MUEBLES', 'GENERAL'],
      ['03', '43300', 'EQUIPO DE COMPUTACION', '1.2.3.03', 'EQUIPO DE COMPUTACION', 'GENERAL'],
      ['04', '43400', 'EQUIPO MEDICO', '1.2.3.04', 'EQUIPO MEDICO Y DE LABORATORIO', 'GENERAL'],
      ['05', '43500', 'EQUIPO DE TRANSPORTE', '1.2.3.05', 'EQUIPO DE TRANSPORTE, TRACCION Y ELEVACION', 'VEHICULO'],
      ['06', '41100', 'EDIFICIOS', '1.2.1.01', 'EDIFICACIONES', 'INMUEBLE'],
    ]) {
      _fila(c, f);
    }
    final a = x['AUXILIARES'];
    _fila(a, ['COD_CTA', 'COD_AUX', 'DES_AUXILIAR', 'TIPO_FICHA']);
    for (final f in const [
      ['01', '01', 'ESCRITORIOS', ''],
      ['01', '02', 'SILLAS', ''],
      ['01', '03', 'ESTANTES Y ARCHIVADORES', ''],
      ['01', '', 'MESAS ESCOLARES (deje COD_AUX vacio: la app pone el siguiente)', ''],
      ['03', '01', 'COMPUTADORAS DE ESCRITORIO', ''],
      ['04', '01', 'CAMILLAS', ''],
      ['04', '02', 'SILLAS DE RUEDAS', ''],
      ['05', '01', 'VEHICULOS PESADOS DE CONSTRUCCION', 'VEHICULO'],
      ['05', '02', 'VEHICULOS LIVIANOS (VAGONETAS, MINIBUSES)', 'VEHICULO'],
      ['05', '03', 'MOTOCICLETAS', 'VEHICULO'],
      ['06', '01', 'EDIFICIOS Y CONSTRUCCIONES', 'INMUEBLE'],
    ]) {
      _fila(a, f);
    }
    final i = x['INSTRUCCIONES'];
    for (final l in const [
      'ESTRUCTURA DEL EXCEL PARA IMPORTAR EL CATALOGO CONTABLE (JB-Activos)',
      '',
      'El archivo tiene DOS hojas de datos: PLAN_DE_CUENTAS y AUXILIARES. Cada auxiliar pertenece a UNA cuenta y se relaciona por la columna COD_CTA.',
      'La primera fila de cada hoja son los ENCABEZADOS (no los cambie ni los borre). Los datos empiezan en la fila 2.',
      '',
      'HOJA PLAN_DE_CUENTAS',
      '  COD_CTA ............ OBLIGATORIO. Solo digitos. Se completa con ceros a la izquierda al largo configurado (por defecto 2): 1 -> 01.',
      '  PARTIDA ............ opcional. Partida presupuestaria.',
      '  DESCRIPCION_PARTIDA  opcional.',
      '  CUENTA ............. opcional. Codigo contable completo (ej. 1.2.3.01).',
      '  DESCRIPCION_CUENTA . OBLIGATORIO. Nombre de la cuenta.',
      '  TIPO_FICHA ......... opcional: GENERAL (por defecto), VEHICULO (ficha de revaluo tecnico con 4 fotos) o INMUEBLE (avaluo tecnico).',
      '',
      'HOJA AUXILIARES',
      '  COD_CTA ............ OBLIGATORIO. Debe existir en PLAN_DE_CUENTAS (o ya cargada en la app).',
      '  COD_AUX ............ opcional. Solo digitos (por defecto 2). Si lo deja VACIO la app asigna el SIGUIENTE correlativo de esa cuenta.',
      '  DES_AUXILIAR ....... OBLIGATORIO. Ej.: SILLAS, MESAS ESCOLARES, CAMILLAS, SILLAS DE RUEDAS.',
      '  TIPO_FICHA ......... opcional. Si lo deja vacio hereda el de la cuenta.',
      '',
      'REGLAS',
      '  - Los codigos deben ser TEXTO (si Excel quita el 0 inicial, la app lo repone).',
      '  - Importar dos veces el mismo archivo NO duplica: actualiza por (COD_CTA) y (COD_CTA + COD_AUX).',
      '  - Un auxiliar nuevo tendra el codigo impreso EDIF-AMB-CTAAUX-CORR (cuenta y auxiliar unidos, maximo 15 caracteres con guiones).',
      '  - Las filas con error se informan al terminar; las demas se importan.',
    ]) {
      i.appendRow([TextCellValue(l)]);
    }
    x.delete('Sheet1');
    x.setDefaultSheet('PLAN_DE_CUENTAS');
    return Uint8List.fromList(x.save()!);
  }

  /// Catálogo actual (cuentas y auxiliares) en el mismo formato de la plantilla.
  Future<Uint8List> exportarCatalogo() async {
    final x = Excel.createExcel();
    final c = x['PLAN_DE_CUENTAS'];
    _fila(c, ['COD_CTA', 'PARTIDA', 'DESCRIPCION_PARTIDA', 'CUENTA', 'DESCRIPCION_CUENTA', 'TIPO_FICHA']);
    final a = x['AUXILIARES'];
    _fila(a, ['COD_CTA', 'COD_AUX', 'DES_AUXILIAR', 'TIPO_FICHA']);
    String t(Object? o) => (o ?? '').toString();
    for (final cta in await _repo.cuentas()) {
      _fila(c, [t(cta['cod_cta']), t(cta['partida']), t(cta['descripcion_partida']), t(cta['cuenta']), t(cta['descripcion_cuenta']), t(cta['tipo_ficha'])]);
      for (final aux in await _repo.auxiliares(cta['id_cta'] as int)) {
        _fila(a, [t(cta['cod_cta']), t(aux['cod_aux']), t(aux['des_auxiliar']), t(aux['tipo_ficha'])]);
      }
    }
    x.delete('Sheet1');
    return Uint8List.fromList(x.save()!);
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
