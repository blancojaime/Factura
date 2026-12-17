import 'dart:math';

import 'package:sqflite/sqflite.dart';

import '../models/entidad.dart';

import '../utils/codificacion.dart';
import 'app_database.dart';

typedef Fila = Map<String, Object?>;

const kSectores = [
  'EJECUTIVO MUNICIPAL',
  'LEGISLATIVO MUNICIPAL',
  'SALUD',
  'EDUCACIÓN',
  'SEGURIDAD CIUDADANA',
  'OTROS',
];
const kEstados = ['BUENO', 'REGULAR', 'MALO', 'DE BAJA'];

/// Estado provisorio de un activo recién codificado, antes de completar su ficha.
const kEstadoPendiente = 'PENDIENTE';
const kMateriales = ['MADERA', 'MELAMINA', 'METAL', 'PLASTICO', 'VIDRIO', 'CUERO', 'TELA', 'OTRO'];

class ActivoFiltro {
  final String texto;
  final int? idEdificio;
  final int? idAmbiente;
  final bool soloPendientes; // fichas sin completar
  const ActivoFiltro({this.texto = '', this.idEdificio, this.idAmbiente, this.soloPendientes = false});

  @override
  bool operator ==(Object other) =>
      other is ActivoFiltro && other.texto == texto && other.idEdificio == idEdificio && other.idAmbiente == idAmbiente && other.soloPendientes == soloPendientes;
  @override
  int get hashCode => Object.hash(texto, idEdificio, idAmbiente, soloPendientes);
}

/// Columnas editables de `activos_fijos` (lista blanca para insertar/actualizar).
const kCamposActivo = [
  'id_edificio', 'id_ambiente', 'id_cta', 'id_aux_cta', 'codigo_ant', 'descripcion', 'cantidad',
  'estado', 'material', 'marca', 'serie', 'alto', 'ancho', 'largo', 'costo_unit', 'donacion',
  'des_responsable', 'cargo_responsable', 'foto_1', 'foto_2', 'foto_3', 'foto_serie', 'observacion',
  'color', 'ficha_completa', 'sticker_impreso',
];

class Repository {
  Repository(this._adb);
  final AppDatabase _adb;

  Future<Database> get _db => _adb.db;

  // ───────────────────────── Configuración ─────────────────────────
  Future<ConfigCodificacion> getConfig() async {
    final d = await _db;
    final r = await d.query('config_codificacion', limit: 1);
    return r.isEmpty ? const ConfigCodificacion() : ConfigCodificacion.fromMap(r.first);
  }

  Future<void> setConfig(ConfigCodificacion c) async {
    final err = c.validar();
    if (err != null) throw CodificacionException(err);
    final d = await _db;
    await d.transaction((t) async {
      await t.delete('config_codificacion');
      await t.insert('config_codificacion', c.toMap());
    });
  }

  // ───────────────────────── Edificios ─────────────────────────
  Future<List<Fila>> edificios() async {
    final d = await _db;
    return d.rawQuery('''
SELECT e.*, (SELECT COUNT(*) FROM activos_fijos a WHERE a.id_edificio = e.id_edificio) AS n_activos,
       (SELECT COUNT(*) FROM ambientes m WHERE m.id_edificio = e.id_edificio) AS n_ambientes
FROM edificios e ORDER BY e.cod_edif''');
  }

  Future<String> siguienteCodEdif() async {
    final cfg = await getConfig();
    final d = await _db;
    final r = await d.rawQuery('SELECT COALESCE(MAX(CAST(cod_edif AS INTEGER)), 0) + 1 AS n FROM edificios');
    return r.first['n'].toString().padLeft(cfg.lenEdif, '0');
  }

  /// Inserta o actualiza (si `id_edificio` viene). Normaliza `cod_edif` con ceros.
  Future<int> guardarEdificio(Fila datos) async {
    final cfg = await getConfig();
    final d = await _db;
    final m = Map<String, Object?>.from(datos);
    m['cod_edif'] = Codificador.pad(m['cod_edif'].toString(), cfg.lenEdif, campo: 'Código de edificio');
    final id = m.remove('id_edificio') as int?;
    if (id == null) return d.insert('edificios', m);
    await d.update('edificios', m, where: 'id_edificio = ?', whereArgs: [id]);
    return id;
  }

  Future<void> eliminarEdificio(int id) async {
    final d = await _db;
    await d.delete('edificios', where: 'id_edificio = ?', whereArgs: [id]);
  }

  // ───────────────────────── Ambientes ─────────────────────────
  Future<List<Fila>> ambientes(int idEdificio) async {
    final d = await _db;
    return d.rawQuery('''
SELECT m.*, (SELECT COUNT(*) FROM activos_fijos a WHERE a.id_ambiente = m.id_ambiente) AS n_activos
FROM ambientes m WHERE m.id_edificio = ? ORDER BY m.cod_amb''', [idEdificio]);
  }

  Future<String> siguienteCodAmb(int idEdificio) async {
    final cfg = await getConfig();
    final d = await _db;
    final r = await d.rawQuery(
        'SELECT COALESCE(MAX(CAST(cod_amb AS INTEGER)), 0) + 1 AS n FROM ambientes WHERE id_edificio = ?',
        [idEdificio]);
    return r.first['n'].toString().padLeft(cfg.lenAmb, '0');
  }

  Future<int> guardarAmbiente(Fila datos) async {
    final cfg = await getConfig();
    final d = await _db;
    final m = Map<String, Object?>.from(datos);
    m['cod_amb'] = Codificador.pad(m['cod_amb'].toString(), cfg.lenAmb, campo: 'Código de ambiente');
    final id = m.remove('id_ambiente') as int?;
    if (id == null) return d.insert('ambientes', m);
    await d.update('ambientes', m, where: 'id_ambiente = ?', whereArgs: [id]);
    return id;
  }

  Future<void> eliminarAmbiente(int id) async {
    final d = await _db;
    await d.delete('ambientes', where: 'id_ambiente = ?', whereArgs: [id]);
  }

  // ───────────────────────── Cuentas y auxiliares ─────────────────────────
  Future<List<Fila>> cuentas() async {
    final d = await _db;
    return d.query('cuentas', orderBy: 'cod_cta');
  }

  Future<List<Fila>> auxiliares(int idCta) async {
    final d = await _db;
    return d.query('aux_cta', where: 'id_cta = ?', whereArgs: [idCta], orderBy: 'cod_aux');
  }

  Future<int> guardarCuenta(Fila datos) async {
    final cfg = await getConfig();
    final d = await _db;
    final m = Map<String, Object?>.from(datos);
    m['cod_cta'] = Codificador.pad(m['cod_cta'].toString(), cfg.lenCta, campo: 'Código de cuenta');
    final id = m.remove('id_cta') as int?;
    if (id == null) return d.insert('cuentas', m);
    await d.update('cuentas', m, where: 'id_cta = ?', whereArgs: [id]);
    return id;
  }

  Future<void> eliminarCuenta(int id) async {
    final d = await _db;
    await d.delete('cuentas', where: 'id_cta = ?', whereArgs: [id]);
  }

  Future<int> guardarAuxiliar(Fila datos) async {
    final cfg = await getConfig();
    final d = await _db;
    final m = Map<String, Object?>.from(datos);
    m['cod_aux'] = Codificador.pad(m['cod_aux'].toString(), cfg.lenAux, campo: 'Código de auxiliar');
    final id = m.remove('id_aux_cta') as int?;
    if (id == null) return d.insert('aux_cta', m);
    await d.update('aux_cta', m, where: 'id_aux_cta = ?', whereArgs: [id]);
    return id;
  }

  Future<void> eliminarAuxiliar(int id) async {
    final d = await _db;
    await d.delete('aux_cta', where: 'id_aux_cta = ?', whereArgs: [id]);
  }

  /// Importa/actualiza cuentas (upsert por `cod_cta`). Devuelve (insertadas, actualizadas, omitidas).
  Future<({int nuevas, int actualizadas, List<String> errores})> importarCuentas(
      List<Fila> filas) async {
    final cfg = await getConfig();
    final d = await _db;
    var nuevas = 0, act = 0;
    final errores = <String>[];
    await d.transaction((t) async {
      var n = 1;
      for (final f in filas) {
        n++;
        try {
          final cod = Codificador.pad(f['cod_cta'].toString(), cfg.lenCta, campo: 'cod_cta');
          final datos = {...f, 'cod_cta': cod};
          final ex = await t.query('cuentas', columns: ['id_cta'], where: 'cod_cta = ?', whereArgs: [cod]);
          if (ex.isEmpty) {
            await t.insert('cuentas', datos);
            nuevas++;
          } else {
            await t.update('cuentas', datos, where: 'id_cta = ?', whereArgs: [ex.first['id_cta']]);
            act++;
          }
        } on CodificacionException catch (e) {
          errores.add('Fila $n: $e');
        }
      }
    });
    return (nuevas: nuevas, actualizadas: act, errores: errores);
  }

  /// Importa auxiliares; cada fila trae `cod_cta` para resolver la cuenta.
  Future<({int nuevas, int actualizadas, List<String> errores})> importarAuxiliares(
      List<Fila> filas) async {
    final cfg = await getConfig();
    final d = await _db;
    var nuevas = 0, act = 0;
    final errores = <String>[];
    await d.transaction((t) async {
      var n = 1;
      for (final f in filas) {
        n++;
        try {
          final codCta = Codificador.pad(f['cod_cta'].toString(), cfg.lenCta, campo: 'cod_cta');
          final codAux = Codificador.pad(f['cod_aux'].toString(), cfg.lenAux, campo: 'cod_aux');
          final c = await t.query('cuentas', columns: ['id_cta'], where: 'cod_cta = ?', whereArgs: [codCta]);
          if (c.isEmpty) {
            errores.add('Fila $n: la cuenta $codCta no existe (importe primero el Plan de Cuentas).');
            continue;
          }
          final idCta = c.first['id_cta'] as int;
          final datos = {'id_cta': idCta, 'cod_aux': codAux, 'des_auxiliar': f['des_auxiliar']};
          final ex = await t.query('aux_cta',
              columns: ['id_aux_cta'], where: 'id_cta = ? AND cod_aux = ?', whereArgs: [idCta, codAux]);
          if (ex.isEmpty) {
            await t.insert('aux_cta', datos);
            nuevas++;
          } else {
            await t.update('aux_cta', datos, where: 'id_aux_cta = ?', whereArgs: [ex.first['id_aux_cta']]);
            act++;
          }
        } on CodificacionException catch (e) {
          errores.add('Fila $n: $e');
        }
      }
    });
    return (nuevas: nuevas, actualizadas: act, errores: errores);
  }

  // ───────────────────────── Activos fijos ─────────────────────────
  static const _selectActivo = '''
SELECT a.*, e.cod_edif, e.descripcion AS des_edificio, m.cod_amb, m.des_ambiente, m.responsable AS resp_ambiente,
       c.cod_cta, c.descripcion_cuenta, x.cod_aux, x.des_auxiliar
FROM activos_fijos a
JOIN edificios e ON e.id_edificio = a.id_edificio
JOIN ambientes m ON m.id_ambiente = a.id_ambiente
JOIN cuentas c ON c.id_cta = a.id_cta
JOIN aux_cta x ON x.id_aux_cta = a.id_aux_cta''';

  Future<List<Fila>> activos([ActivoFiltro f = const ActivoFiltro()]) async {
    final d = await _db;
    final where = <String>[];
    final args = <Object?>[];
    if (f.idEdificio != null) {
      where.add('a.id_edificio = ?');
      args.add(f.idEdificio);
    }
    if (f.idAmbiente != null) {
      where.add('a.id_ambiente = ?');
      args.add(f.idAmbiente);
    }
    if (f.soloPendientes) where.add('COALESCE(a.ficha_completa, 0) = 0');
    final t = f.texto.trim();
    if (t.isNotEmpty) {
      where.add('(a.codigo_af LIKE ? OR a.descripcion LIKE ? OR a.serie LIKE ? OR a.marca LIKE ? OR a.codigo_ant LIKE ?)');
      args.addAll(List.filled(5, '%$t%'));
    }
    final r = await d.rawQuery(
        '$_selectActivo ${where.isEmpty ? '' : 'WHERE ${where.join(' AND ')}'} ORDER BY a.codigo_af', args);
    return r.map(_conFormato).toList();
  }

  /// Agrega `codigo_fmt` (EDIF-AMB-CTA.AUX-CORR) a una fila de activo.
  static Fila _conFormato(Fila r) => {
        ...r,
        'codigo_fmt': Codificador.formatear(
          codEdif: r['cod_edif'].toString(),
          codAmb: r['cod_amb'].toString(),
          codCta: r['cod_cta'].toString(),
          codAux: r['cod_aux'].toString(),
          codigoAf: r['codigo_af'].toString(),
        ),
      };

  /// Activos por id (para generar etiquetas de una selección concreta).
  Future<List<Fila>> activosPorIds(List<int> ids) async {
    if (ids.isEmpty) return [];
    final d = await _db;
    final out = <Fila>[];
    for (var i = 0; i < ids.length; i += 500) {
      final lote = ids.sublist(i, i + 500 > ids.length ? ids.length : i + 500);
      final r = await d.rawQuery(
          '$_selectActivo WHERE a.id_activo IN (${List.filled(lote.length, '?').join(',')}) ORDER BY a.codigo_af', lote);
      out.addAll(r.map(_conFormato));
    }
    return out;
  }

  Future<Fila?> activo(int id) async {
    final d = await _db;
    final r = await d.rawQuery('$_selectActivo WHERE a.id_activo = ?', [id]);
    return r.isEmpty ? null : _conFormato(r.first);
  }

  /// Crea [copias] activos con la misma ficha. Cada uno obtiene su correlativo dentro de una
  /// única transacción, reiniciando en 1 para la combinación edificio+ambiente+cuenta+auxiliar.
  /// Devuelve los códigos generados (sin separadores).
  Future<List<String>> crearActivos(Fila datos, {int copias = 1}) async {
    final r = await crearLote([(datos: datos, copias: copias)]);
    return r.map((e) => e.codigo).toList();
  }

  /// Crea varios grupos de activos en UNA sola transacción (todo o nada).
  Future<List<({int id, String codigo})>> crearLote(List<({Fila datos, int copias})> grupos) async {
    for (final g in grupos) {
      if (g.copias < 1) throw CodificacionException('La cantidad de copias debe ser al menos 1.');
    }
    final d = await _db;
    return d.transaction((t) async {
      final cfg = await _configTx(t);
      final inv = (await _entidadTx(t)).codInventariador;
      final out = <({int id, String codigo})>[];
      for (final g in grupos) {
        out.addAll(await _crearEnTx(t, cfg, inv, g.datos, g.copias));
      }
      return out;
    });
  }

  Future<List<({int id, String codigo})>> _crearEnTx(
      Transaction t, ConfigCodificacion cfg, String inv, Fila datos, int copias) async {
    final idEdif = datos['id_edificio'] as int;
    final idAmb = datos['id_ambiente'] as int;
    final idCta = datos['id_cta'] as int;
    final idAux = datos['id_aux_cta'] as int;
    final cods = await _codigosTx(t, idEdif, idAmb, idCta, idAux);

    final r = await t.rawQuery('''
SELECT COALESCE(MAX(correlativo), 0) + 1 AS siguiente
FROM activos_fijos
WHERE id_edificio = ? AND id_ambiente = ? AND id_cta = ? AND id_aux_cta = ?''',
        [idEdif, idAmb, idCta, idAux]);
    var corr = (r.first['siguiente'] as num).toInt();

    final generados = <({int id, String codigo})>[];
    for (var i = 0; i < copias; i++, corr++) {
      final codigo = Codificador.generar(
        codEdif: cods.edif,
        codAmb: cods.amb,
        codCta: cods.cta,
        codAux: cods.aux,
        correlativo: corr,
        cfg: cfg,
      );
      final ahora = DateTime.now().toIso8601String();
      final m = <String, Object?>{
        for (final k in kCamposActivo)
          if (datos.containsKey(k)) k: datos[k],
      }
        ..['correlativo'] = corr
        ..['codigo_af'] = codigo
        ..['fecha_registro'] = ahora
        ..['fecha_modificacion'] = ahora
        ..['uid'] = nuevoUid(inv)
        ..['inventariador'] = inv;
      try {
        final id = await t.insert('activos_fijos', m);
        generados.add((id: id, codigo: codigo));
      } on DatabaseException catch (e) {
        if (e.isUniqueConstraintError()) {
          throw CodificacionException(
              'El código $codigo ya existe. Revise que los códigos de cuenta/auxiliar no se repitan al rellenar con ceros.');
        }
        rethrow;
      }
    }
    return generados;
  }

  static final _rnd = Random.secure();

  /// Identificador único del registro, estable entre dispositivos (clave de consolidación).
  static String nuevoUid(String inv) {
    final r = List.generate(4, (_) => _rnd.nextInt(256).toRadixString(16).padLeft(2, '0')).join();
    return '$inv-${DateTime.now().millisecondsSinceEpoch.toRadixString(36)}-$r';
  }

  /// Código que se asignaría hoy (solo vista previa; la asignación real ocurre en la transacción).
  Future<({String codigo, String formateado})?> previsualizarCodigo(
      int idEdif, int idAmb, int idCta, int idAux) async {
    final d = await _db;
    try {
      final cfg = await _configTx(d);
      final c = await _codigosTx(d, idEdif, idAmb, idCta, idAux);
      final r = await d.rawQuery('''
SELECT COALESCE(MAX(correlativo), 0) + 1 AS siguiente FROM activos_fijos
WHERE id_edificio = ? AND id_ambiente = ? AND id_cta = ? AND id_aux_cta = ?''', [idEdif, idAmb, idCta, idAux]);
      final codigo = Codificador.generar(
          codEdif: c.edif, codAmb: c.amb, codCta: c.cta, codAux: c.aux,
          correlativo: (r.first['siguiente'] as num).toInt(), cfg: cfg);
      return (
        codigo: codigo,
        formateado: Codificador.formatear(
            codEdif: c.edif, codAmb: c.amb, codCta: c.cta, codAux: c.aux, codigoAf: codigo),
      );
    } on CodificacionException {
      return null;
    }
  }

  /// Actualiza los datos descriptivos. Edificio/ambiente/cuenta/auxiliar/correlativo/código no cambian.
  Future<void> actualizarActivo(int id, Fila datos) async {
    final d = await _db;
    const fijos = {'id_edificio', 'id_ambiente', 'id_cta', 'id_aux_cta'};
    final m = <String, Object?>{
      for (final k in kCamposActivo)
        if (!fijos.contains(k) && datos.containsKey(k)) k: datos[k],
      'fecha_modificacion': DateTime.now().toIso8601String(),
    };
    await d.update('activos_fijos', m, where: 'id_activo = ?', whereArgs: [id]);
  }

  /// Elimina el activo. Devuelve las rutas de fotos que ya no usa ningún otro registro.
  Future<List<String>> eliminarActivo(int id) async {
    final d = await _db;
    final a = await activo(id);
    if (a == null) return [];
    await d.delete('activos_fijos', where: 'id_activo = ?', whereArgs: [id]);
    final huerfanas = <String>[];
    for (final k in ['foto_1', 'foto_2', 'foto_3', 'foto_serie']) {
      final ruta = a[k] as String?;
      if (ruta == null || ruta.isEmpty) continue;
      final usos = Sqflite.firstIntValue(await d.rawQuery(
              'SELECT COUNT(*) FROM activos_fijos WHERE foto_1 = ?1 OR foto_2 = ?1 OR foto_3 = ?1 OR foto_serie = ?1',
              [ruta])) ??
          0;
      if (usos == 0) huerfanas.add(ruta);
    }
    return huerfanas;
  }

  // ───────────────────────── Estadísticas ─────────────────────────
  Future<Fila> estadisticas() async {
    final d = await _db;
    final r = await d.rawQuery('''
SELECT (SELECT COUNT(*) FROM edificios) AS edificios,
       (SELECT COUNT(*) FROM ambientes) AS ambientes,
       (SELECT COUNT(*) FROM cuentas) AS cuentas,
       (SELECT COUNT(*) FROM activos_fijos) AS activos,
       (SELECT COALESCE(SUM(cantidad * costo_unit), 0) FROM activos_fijos) AS valor''');
    return r.first;
  }

  // ───────────────────────── Entidad / equipo ─────────────────────────
  Future<ConfigEntidad> getEntidad() async {
    final d = await _db;
    return _entidadTx(d);
  }

  Future<void> setEntidad(ConfigEntidad c) async {
    final d = await _db;
    await d.transaction((t) async {
      for (final e in c.toMap().entries) {
        await t.insert('config_app', {'clave': e.key, 'valor': e.value},
            conflictAlgorithm: ConflictAlgorithm.replace);
      }
    });
  }

  Future<ConfigEntidad> _entidadTx(DatabaseExecutor t) async {
    final r = await t.query('config_app');
    return ConfigEntidad.fromMap({for (final f in r) f['clave'] as String: (f['valor'] ?? '') as String});
  }

  // ───────────────────────── Catálogo plano, etiquetas y reportes ─────────────────────────
  /// Todos los auxiliares con su cuenta (para el selector que relaciona auxiliar → cuenta).
  Future<List<Fila>> auxiliaresConCuenta() async {
    final d = await _db;
    return d.rawQuery('''
SELECT x.*, c.cod_cta, c.descripcion_cuenta
FROM aux_cta x JOIN cuentas c ON c.id_cta = x.id_cta
ORDER BY c.cod_cta, x.cod_aux''');
  }

  Future<void> marcarEtiquetasImpresas(List<int> ids) async {
    if (ids.isEmpty) return;
    final d = await _db;
    await d.transaction((t) async {
      for (final id in ids) {
        await t.update('activos_fijos', {'sticker_impreso': 1}, where: 'id_activo = ?', whereArgs: [id]);
      }
    });
  }

  /// Ambientes con cantidad de activos y responsable (del ambiente, o el más frecuente entre
  /// sus activos, o el del edificio). Alimenta el acta de visita.
  Future<List<Fila>> ambientesResumen(int idEdificio) async {
    final d = await _db;
    final r = await d.rawQuery('''
SELECT m.id_ambiente, m.cod_amb, m.des_ambiente,
  COALESCE((SELECT SUM(COALESCE(a.cantidad, 1)) FROM activos_fijos a WHERE a.id_ambiente = m.id_ambiente), 0) AS cantidad,
  COALESCE(NULLIF(TRIM(m.responsable), ''),
    (SELECT a.des_responsable FROM activos_fijos a
       WHERE a.id_ambiente = m.id_ambiente AND a.des_responsable IS NOT NULL AND TRIM(a.des_responsable) <> ''
       GROUP BY a.des_responsable ORDER BY COUNT(*) DESC LIMIT 1),
    (SELECT e.responsable FROM edificios e WHERE e.id_edificio = m.id_edificio), '') AS responsable
FROM ambientes m WHERE m.id_edificio = ? ORDER BY m.cod_amb''', [idEdificio]);
    return r;
  }

  /// Conteos por (ambiente, auxiliar, estado) de un edificio para el Reporte de Asignación.
  Future<List<Fila>> asignacionFilas(int idEdificio) async {
    final d = await _db;
    return d.rawQuery('''
SELECT m.des_ambiente AS ambiente, x.des_auxiliar AS auxiliar, a.estado AS estado,
       SUM(COALESCE(a.cantidad, 1)) AS n
FROM activos_fijos a
JOIN ambientes m ON m.id_ambiente = a.id_ambiente
JOIN aux_cta x ON x.id_aux_cta = a.id_aux_cta
WHERE a.id_edificio = ?
GROUP BY m.id_ambiente, x.id_aux_cta, a.estado
ORDER BY m.cod_amb, x.des_auxiliar''', [idEdificio]);
  }

  // ───────────────────────── Actas de visita ─────────────────────────
  Future<Fila?> ultimaActa(int idEdificio) async {
    final d = await _db;
    final r = await d.query('actas_visita',
        where: 'id_edificio = ?', whereArgs: [idEdificio], orderBy: 'id_acta DESC', limit: 1);
    return r.isEmpty ? null : r.first;
  }

  Future<void> guardarActa(int idEdificio, DateTime fecha, String firmantesJson, {String? observacion}) async {
    final d = await _db;
    await d.insert('actas_visita', {
      'id_edificio': idEdificio,
      'fecha': fecha.toIso8601String(),
      'firmantes': firmantesJson,
      'observacion': observacion,
    });
  }

  Future<Database> get database => _db;

  // ───────────────────────── Helpers privados ─────────────────────────
  Future<ConfigCodificacion> _configTx(DatabaseExecutor t) async {
    final r = await t.query('config_codificacion', limit: 1);
    return r.isEmpty ? const ConfigCodificacion() : ConfigCodificacion.fromMap(r.first);
  }

  Future<({String edif, String amb, String cta, String aux})> _codigosTx(
      DatabaseExecutor t, int idEdif, int idAmb, int idCta, int idAux) async {
    final r = await t.rawQuery('''
SELECT e.cod_edif, m.cod_amb, c.cod_cta, x.cod_aux
FROM edificios e, ambientes m, cuentas c, aux_cta x
WHERE e.id_edificio = ? AND m.id_ambiente = ? AND m.id_edificio = e.id_edificio
  AND c.id_cta = ? AND x.id_aux_cta = ? AND x.id_cta = c.id_cta''', [idEdif, idAmb, idCta, idAux]);
    if (r.isEmpty) {
      throw CodificacionException(
          'Combinación inválida: el ambiente debe pertenecer al edificio y el auxiliar a la cuenta.');
    }
    final f = r.first;
    return (
      edif: f['cod_edif'].toString(),
      amb: f['cod_amb'].toString(),
      cta: f['cod_cta'].toString(),
      aux: f['cod_aux'].toString(),
    );
  }
}
