import 'dart:io';

import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';
import 'package:sqflite/sqflite.dart';

/// Acceso único a la base SQLite local.
class AppDatabase {
  AppDatabase._();
  static final AppDatabase instance = AppDatabase._();

  static const _nombreDb = 'spec_af.db';
  static const versionEsquema = 4;
  Database? _db;

  /// Permite inyectar una base (tests).
  void usar(Database db) => _db = db;

  Future<Directory> docsDir() => getApplicationDocumentsDirectory();

  Future<String> dbPath() async => p.join((await docsDir()).path, _nombreDb);

  Future<Database> get db async => _db ??= await _abrir();

  Future<Database> _abrir() async {
    final path = await dbPath();
    return openDatabase(
      path,
      version: versionEsquema,
      onConfigure: (d) async => d.execute('PRAGMA foreign_keys = ON'),
      onCreate: crearEsquema,
      onUpgrade: migrar,
    );
  }

  Future<void> cerrar() async {
    await _db?.close();
    _db = null;
  }

  static Future<void> crearEsquema(Database d, int version) async {
    final b = d.batch();
    b.execute('''
CREATE TABLE edificios (
  id_edificio INTEGER PRIMARY KEY AUTOINCREMENT,
  cod_edif TEXT UNIQUE NOT NULL,
  descripcion TEXT NOT NULL,
  sector TEXT,
  ubicacion_gps TEXT,
  direccion TEXT,
  responsable TEXT,
  cargo TEXT,
  foto_1 TEXT,
  foto_acta TEXT,
  observacion TEXT
)''');
    b.execute('''
CREATE TABLE ambientes (
  id_ambiente INTEGER PRIMARY KEY AUTOINCREMENT,
  id_edificio INTEGER NOT NULL,
  cod_amb TEXT NOT NULL,
  des_ambiente TEXT NOT NULL,
  observacion TEXT,
  responsable TEXT,
  UNIQUE (id_edificio, cod_amb),
  FOREIGN KEY (id_edificio) REFERENCES edificios (id_edificio) ON DELETE CASCADE
)''');
    b.execute('''
CREATE TABLE cuentas (
  id_cta INTEGER PRIMARY KEY AUTOINCREMENT,
  cod_cta TEXT UNIQUE NOT NULL,
  partida TEXT,
  descripcion_partida TEXT,
  cuenta TEXT,
  descripcion_cuenta TEXT NOT NULL,
  tipo_ficha TEXT DEFAULT 'GENERAL'
)''');
    b.execute('''
CREATE TABLE aux_cta (
  id_aux_cta INTEGER PRIMARY KEY AUTOINCREMENT,
  id_cta INTEGER NOT NULL,
  cod_aux TEXT NOT NULL,
  des_auxiliar TEXT NOT NULL,
  tipo_ficha TEXT DEFAULT 'GENERAL',
  UNIQUE (id_cta, cod_aux),
  FOREIGN KEY (id_cta) REFERENCES cuentas (id_cta) ON DELETE CASCADE
)''');
    b.execute('''
CREATE TABLE activos_fijos (
  id_activo INTEGER PRIMARY KEY AUTOINCREMENT,
  id_edificio INTEGER NOT NULL,
  id_ambiente INTEGER NOT NULL,
  id_cta INTEGER NOT NULL,
  id_aux_cta INTEGER NOT NULL,
  correlativo INTEGER NOT NULL,
  codigo_af TEXT UNIQUE NOT NULL CHECK (length(codigo_af) <= 15),
  codigo_ant TEXT,
  descripcion TEXT NOT NULL,
  cantidad INTEGER DEFAULT 1,
  estado TEXT NOT NULL,
  material TEXT,
  marca TEXT,
  serie TEXT,
  alto REAL,
  ancho REAL,
  largo REAL,
  costo_unit REAL DEFAULT 0,
  donacion INTEGER DEFAULT 0,
  des_responsable TEXT,
  cargo_responsable TEXT,
  foto_1 TEXT,
  foto_2 TEXT,
  foto_3 TEXT,
  foto_serie TEXT,
  observacion TEXT,
  fecha_registro TEXT,
  color TEXT,
  uid TEXT,
  inventariador TEXT,
  fecha_modificacion TEXT,
  ficha_completa INTEGER DEFAULT 0,
  sticker_impreso INTEGER DEFAULT 0,
  anulado INTEGER DEFAULT 0,
  motivo_anulacion TEXT,
  fecha_anulacion TEXT,
  anulado_por TEXT,
  foto_4 TEXT,
  tipo_ficha TEXT DEFAULT 'GENERAL',
  datos_tec TEXT,
  situacion TEXT DEFAULT 'EN_USO',
  UNIQUE (id_edificio, id_ambiente, id_cta, id_aux_cta, correlativo),
  FOREIGN KEY (id_edificio) REFERENCES edificios (id_edificio),
  FOREIGN KEY (id_ambiente) REFERENCES ambientes (id_ambiente),
  FOREIGN KEY (id_cta) REFERENCES cuentas (id_cta),
  FOREIGN KEY (id_aux_cta) REFERENCES aux_cta (id_aux_cta)
)''');
    b.execute('''
CREATE TABLE config_codificacion (
  len_edif INTEGER DEFAULT 3,
  len_amb INTEGER DEFAULT 2,
  len_cta INTEGER DEFAULT 2,
  len_aux INTEGER DEFAULT 2,
  len_corr INTEGER DEFAULT 2,
  CHECK (len_edif + len_amb + len_cta + len_aux + len_corr <= 15)
)''');
    b.execute(_ddlConfigApp);
    b.execute(_ddlActas);
    for (final ddl in _ddlV3) {
      b.execute(ddl);
    }
    b.execute('CREATE INDEX idx_amb_edif ON ambientes (id_edificio)');
    b.execute('CREATE INDEX idx_aux_cta ON aux_cta (id_cta)');
    b.execute('CREATE INDEX idx_af_edif_amb ON activos_fijos (id_edificio, id_ambiente)');
    b.execute('CREATE INDEX idx_af_uid ON activos_fijos (uid)');
    b.execute(
        'INSERT INTO config_codificacion (len_edif, len_amb, len_cta, len_aux, len_corr) VALUES (3, 2, 2, 3, 2)');
    await b.commit(noResult: true);
  }

  static const _ddlConfigApp = '''
CREATE TABLE config_app (
  clave TEXT PRIMARY KEY,
  valor TEXT
)''';

  static const _ddlActas = '''
CREATE TABLE actas_visita (
  id_acta INTEGER PRIMARY KEY AUTOINCREMENT,
  id_edificio INTEGER NOT NULL,
  fecha TEXT NOT NULL,
  firmantes TEXT,
  observacion TEXT,
  FOREIGN KEY (id_edificio) REFERENCES edificios (id_edificio) ON DELETE CASCADE
)''';

  /// Tablas nuevas de la versión 3: usuarios, sistema (licencia) y documentos de almacén.
  static const _ddlV3 = [
    '''
CREATE TABLE IF NOT EXISTS usuarios (
  id_usuario INTEGER PRIMARY KEY AUTOINCREMENT,
  usuario TEXT UNIQUE NOT NULL COLLATE NOCASE,
  nombre TEXT NOT NULL,
  cargo TEXT,
  rol TEXT NOT NULL,
  salt TEXT NOT NULL,
  hash TEXT NOT NULL,
  activo INTEGER DEFAULT 1,
  creado TEXT,
  ultimo_acceso TEXT
)''',
    '''
CREATE TABLE IF NOT EXISTS sistema (
  clave TEXT PRIMARY KEY,
  valor TEXT
)''',
    '''
CREATE TABLE IF NOT EXISTS almacen_docs (
  id_doc INTEGER PRIMARY KEY AUTOINCREMENT,
  tipo TEXT NOT NULL,
  numero INTEGER NOT NULL,
  gestion INTEGER NOT NULL,
  fecha TEXT NOT NULL,
  id_doc_origen INTEGER,
  datos TEXT,
  estado TEXT DEFAULT 'VIGENTE',
  creado_por TEXT,
  creado TEXT,
  UNIQUE (tipo, gestion, numero)
)''',
    '''
CREATE TABLE IF NOT EXISTS almacen_items (
  id_item INTEGER PRIMARY KEY AUTOINCREMENT,
  id_doc INTEGER NOT NULL,
  id_aux_cta INTEGER,
  id_activo INTEGER,
  descripcion TEXT,
  marca TEXT,
  modelo TEXT,
  serie TEXT,
  cantidad INTEGER DEFAULT 1,
  costo_unit REAL DEFAULT 0,
  cod_anterior TEXT,
  cod_nuevo TEXT,
  observacion TEXT,
  FOREIGN KEY (id_doc) REFERENCES almacen_docs (id_doc) ON DELETE CASCADE
)''',
    'CREATE INDEX IF NOT EXISTS idx_almitem_doc ON almacen_items (id_doc)',
    'CREATE INDEX IF NOT EXISTS idx_almitem_act ON almacen_items (id_activo)',
  ];

  /// Migraciones incrementales (las bases de la versión 1 conservan sus datos).
  static Future<void> migrar(Database d, int desde, int hasta) async {
    if (desde < 2) {
      final b = d.batch();
      for (final c in [
        'color TEXT',
        'uid TEXT',
        'inventariador TEXT',
        'fecha_modificacion TEXT',
        'ficha_completa INTEGER DEFAULT 1',
        'sticker_impreso INTEGER DEFAULT 0',
      ]) {
        b.execute('ALTER TABLE activos_fijos ADD COLUMN $c');
      }
      b.execute('ALTER TABLE ambientes ADD COLUMN responsable TEXT');
      b.execute("UPDATE activos_fijos SET uid = 'v1-' || lower(hex(randomblob(6))) WHERE uid IS NULL");
      b.execute('UPDATE activos_fijos SET fecha_modificacion = fecha_registro WHERE fecha_modificacion IS NULL');
      b.execute(_ddlConfigApp);
      b.execute(_ddlActas);
      b.execute('CREATE INDEX IF NOT EXISTS idx_af_uid ON activos_fijos (uid)');
      await b.commit(noResult: true);
    }
    if (desde < 3) {
      final b = d.batch();
      for (final c in [
        'anulado INTEGER DEFAULT 0',
        'motivo_anulacion TEXT',
        'fecha_anulacion TEXT',
        'anulado_por TEXT',
        'foto_4 TEXT',
        "tipo_ficha TEXT DEFAULT 'GENERAL'",
        'datos_tec TEXT',
        "situacion TEXT DEFAULT 'EN_USO'",
      ]) {
        b.execute('ALTER TABLE activos_fijos ADD COLUMN $c');
      }
      b.execute("ALTER TABLE aux_cta ADD COLUMN tipo_ficha TEXT DEFAULT 'GENERAL'");
      b.execute("ALTER TABLE cuentas ADD COLUMN tipo_ficha TEXT DEFAULT 'GENERAL'");
      for (final ddl in _ddlV3) {
        b.execute(ddl);
      }
      // Nueva regla: el código impreso (con separadores) no pasa de 15 caracteres → máx. 11 dígitos.
      // Si todavía no hay activos y la configuración excede 11 dígitos, se pasa a 3-2-2-2-2.
      b.execute('''
UPDATE config_codificacion SET len_edif = 3, len_amb = 2, len_cta = 2, len_aux = 2, len_corr = 2
WHERE (len_edif + len_amb + len_cta + len_aux + len_corr) > 11
  AND NOT EXISTS (SELECT 1 FROM activos_fijos)''');
      await b.commit(noResult: true);
      await _ajustarCodigosAntiguos(d);
    }
    if (desde < 4) {
      // Versión 4: cuenta y auxiliar contable van unidos (sin punto) y el auxiliar pasa a 3 dígitos.
      // Solo se cambia si todavía no hay activos y la configuración era la estándar anterior (3-2-2-2-2).
      await d.execute('''
UPDATE config_codificacion SET len_aux = 3
WHERE len_edif = 3 AND len_amb = 2 AND len_cta = 2 AND len_aux = 2 AND len_corr = 2
  AND NOT EXISTS (SELECT 1 FROM activos_fijos)''');
    }
  }

  /// Si había activos con la configuración antigua (más de 11 dígitos) y todos sus segmentos caben
  /// en 3-2-2-2-2, se recodifican a la nueva estructura (el código impreso queda en ≤15 caracteres).
  /// Si algún segmento no cabe se conserva todo tal cual y se avisa al intentar crear más activos.
  static Future<void> _ajustarCodigosAntiguos(Database d) async {
    final cfg = await d.query('config_codificacion');
    if (cfg.isEmpty) return;
    final c = cfg.first;
    final total = (c['len_edif'] as int) + (c['len_amb'] as int) + (c['len_cta'] as int) + (c['len_aux'] as int) + (c['len_corr'] as int);
    if (total <= 12) return;
    final filas = await d.rawQuery('''
SELECT a.id_activo, a.correlativo, e.cod_edif, m.cod_amb, c.cod_cta, x.cod_aux
FROM activos_fijos a JOIN edificios e ON e.id_edificio = a.id_edificio JOIN ambientes m ON m.id_ambiente = a.id_ambiente
JOIN cuentas c ON c.id_cta = a.id_cta JOIN aux_cta x ON x.id_aux_cta = a.id_aux_cta''');
    int? n(Object? v) => int.tryParse('$v');
    final caben = filas.every((r) =>
        (n(r['cod_edif']) ?? 1000) < 1000 && (n(r['cod_amb']) ?? 100) < 100 && (n(r['cod_cta']) ?? 100) < 100 &&
        (n(r['cod_aux']) ?? 100) < 100 && ((r['correlativo'] as num).toInt()) < 100);
    final sueltos = await d.rawQuery('''
SELECT (SELECT COUNT(*) FROM edificios WHERE CAST(cod_edif AS INTEGER) >= 1000 OR cod_edif GLOB '*[^0-9]*') +
       (SELECT COUNT(*) FROM ambientes WHERE CAST(cod_amb AS INTEGER) >= 100 OR cod_amb GLOB '*[^0-9]*') +
       (SELECT COUNT(*) FROM cuentas WHERE CAST(cod_cta AS INTEGER) >= 100 OR cod_cta GLOB '*[^0-9]*') +
       (SELECT COUNT(*) FROM aux_cta WHERE CAST(cod_aux AS INTEGER) >= 100 OR cod_aux GLOB '*[^0-9]*') AS n''');
    if (!caben || (sueltos.first['n'] as num) > 0) return;
    await d.transaction((t) async {
      await t.execute("UPDATE edificios SET cod_edif = printf('%03d', CAST(cod_edif AS INTEGER))");
      await t.execute("UPDATE ambientes SET cod_amb = printf('%02d', CAST(cod_amb AS INTEGER))");
      await t.execute("UPDATE cuentas SET cod_cta = printf('%02d', CAST(cod_cta AS INTEGER))");
      await t.execute("UPDATE aux_cta SET cod_aux = printf('%02d', CAST(cod_aux AS INTEGER))");
      for (final r in filas) {
        final cod = '${n(r['cod_edif'])!.toString().padLeft(3, '0')}${n(r['cod_amb'])!.toString().padLeft(2, '0')}'
            '${n(r['cod_cta'])!.toString().padLeft(2, '0')}${n(r['cod_aux'])!.toString().padLeft(2, '0')}'
            '${(r['correlativo'] as num).toInt().toString().padLeft(2, '0')}';
        await t.update('activos_fijos', {'codigo_af': cod}, where: 'id_activo = ?', whereArgs: [r['id_activo']]);
      }
      await t.execute('UPDATE config_codificacion SET len_edif = 3, len_amb = 2, len_cta = 2, len_aux = 2, len_corr = 2');
    });
  }
}
