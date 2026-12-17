import 'dart:io';

import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';
import 'package:sqflite/sqflite.dart';

/// Acceso único a la base SQLite local.
class AppDatabase {
  AppDatabase._();
  static final AppDatabase instance = AppDatabase._();

  static const _nombreDb = 'spec_af.db';
  static const versionEsquema = 2;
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
  descripcion_cuenta TEXT NOT NULL
)''');
    b.execute('''
CREATE TABLE aux_cta (
  id_aux_cta INTEGER PRIMARY KEY AUTOINCREMENT,
  id_cta INTEGER NOT NULL,
  cod_aux TEXT NOT NULL,
  des_auxiliar TEXT NOT NULL,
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
  len_aux INTEGER DEFAULT 3,
  len_corr INTEGER DEFAULT 5,
  CHECK (len_edif + len_amb + len_cta + len_aux + len_corr <= 15)
)''');
    b.execute(_ddlConfigApp);
    b.execute(_ddlActas);
    b.execute('CREATE INDEX idx_amb_edif ON ambientes (id_edificio)');
    b.execute('CREATE INDEX idx_aux_cta ON aux_cta (id_cta)');
    b.execute('CREATE INDEX idx_af_edif_amb ON activos_fijos (id_edificio, id_ambiente)');
    b.execute('CREATE INDEX idx_af_uid ON activos_fijos (uid)');
    b.execute(
        'INSERT INTO config_codificacion (len_edif, len_amb, len_cta, len_aux, len_corr) VALUES (3, 2, 2, 3, 5)');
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
  }
}
