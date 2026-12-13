-- Esquema relacional (SQLite). Se almacena CIFRADO en reposo (ver securedb.py).
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS meta (clave TEXT PRIMARY KEY, valor TEXT);

CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario TEXT NOT NULL UNIQUE,
    nombre TEXT NOT NULL,
    cargo TEXT DEFAULT '',
    rol TEXT NOT NULL CHECK (rol IN ('ADMIN','RESPONSABLE','COMISION')),
    pwd_hash BLOB NOT NULL,
    salt BLOB NOT NULL,
    iteraciones INTEGER NOT NULL,
    activo INTEGER NOT NULL DEFAULT 1,
    intentos_fallidos INTEGER NOT NULL DEFAULT 0,
    bloqueado_hasta TEXT,
    creado TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);

-- Bitácora de auditoría con encadenamiento de hashes (evidencia de manipulación)
CREATE TABLE IF NOT EXISTS bitacora (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    usuario TEXT NOT NULL,
    accion TEXT NOT NULL,
    entidad TEXT DEFAULT '',
    entidad_id INTEGER,
    detalle TEXT DEFAULT '',
    hash_prev TEXT NOT NULL,
    hash TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS procesos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cuce TEXT NOT NULL UNIQUE,
    entidad TEXT NOT NULL,
    objeto TEXT NOT NULL,
    modelo TEXT NOT NULL,                 -- clave del catálogo (BIENES, OBRAS, ...)
    variante TEXT DEFAULT '',
    metodo TEXT NOT NULL,
    forma_adjudicacion TEXT NOT NULL,
    precio_referencial REAL NOT NULL CHECK (precio_referencial > 0),
    moneda TEXT NOT NULL DEFAULT 'Bs',
    plazo_referencial TEXT DEFAULT '',
    garantia_exceptuada INTEGER NOT NULL DEFAULT 0,
    margenes_json TEXT NOT NULL DEFAULT '{}',        -- factores confirmados por proceso
    margenes_confirmados INTEGER NOT NULL DEFAULT 0,
    formularios_json TEXT,                           -- lista editable de formularios exigidos
    rpa TEXT DEFAULT '', rpa_cargo TEXT DEFAULT '',
    cite TEXT DEFAULT '', unidad_solicitante TEXT DEFAULT '',
    estado TEXT NOT NULL DEFAULT 'EN_PROCESO',
    creado_por TEXT, creado TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    actualizado TEXT
);

CREATE TABLE IF NOT EXISTS cronograma (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    proceso_id INTEGER NOT NULL REFERENCES procesos(id) ON DELETE CASCADE,
    actividad TEXT NOT NULL, fecha TEXT, hora TEXT, lugar TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS actividades_previas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    proceso_id INTEGER NOT NULL REFERENCES procesos(id) ON DELETE CASCADE,
    tipo TEXT NOT NULL CHECK (tipo IN ('INSPECCION_PREVIA','CONSULTAS_ESCRITAS','REUNION_ACLARACION','ENMIENDAS_APROBACION_DBC')),
    fecha TEXT, hora TEXT,
    estado TEXT NOT NULL CHECK (estado IN ('REALIZADA','NO_CORRESPONDE')),
    observaciones TEXT NOT NULL,
    UNIQUE (proceso_id, tipo)
);

-- Ítems / lotes / tramos / paquetes / ramos (unidades de adjudicación)
CREATE TABLE IF NOT EXISTS unidades (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    proceso_id INTEGER NOT NULL REFERENCES procesos(id) ON DELETE CASCADE,
    codigo TEXT NOT NULL, descripcion TEXT NOT NULL,
    cantidad REAL NOT NULL DEFAULT 1, unidad_medida TEXT DEFAULT '',
    precio_referencial REAL NOT NULL CHECK (precio_referencial >= 0)
);

CREATE TABLE IF NOT EXISTS documentos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    proceso_id INTEGER NOT NULL REFERENCES procesos(id) ON DELETE CASCADE,
    proponente_id INTEGER REFERENCES proponentes(id) ON DELETE CASCADE,
    tipo TEXT NOT NULL CHECK (tipo IN ('DBC','PROPUESTA')),
    nombre_archivo TEXT, ruta TEXT, sha256 TEXT, paginas INTEGER, ocr_usado INTEGER DEFAULT 0,
    firmas_json TEXT DEFAULT '[]', advertencias_json TEXT DEFAULT '[]',
    texto_z BLOB,                         -- texto completo comprimido (zlib)
    tablas_z BLOB,                        -- tablas extraídas (JSON comprimido)
    cargado TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);

-- EE.TT. / TDR (CUMPLE-NO CUMPLE) y criterios con puntaje (C-2, consultoría)
CREATE TABLE IF NOT EXISTS requisitos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    proceso_id INTEGER NOT NULL REFERENCES procesos(id) ON DELETE CASCADE,
    unidad_id INTEGER REFERENCES unidades(id) ON DELETE CASCADE,
    codigo TEXT NOT NULL, descripcion TEXT NOT NULL,
    tipo TEXT NOT NULL DEFAULT 'CUMPLE' CHECK (tipo IN ('CUMPLE','PUNTAJE')),
    puntaje_max REAL DEFAULT 0, obligatorio INTEGER NOT NULL DEFAULT 1,
    origen TEXT DEFAULT 'MANUAL'          -- MANUAL | DBC (extraído del PDF)
);

CREATE TABLE IF NOT EXISTS proponentes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    proceso_id INTEGER NOT NULL REFERENCES procesos(id) ON DELETE CASCADE,
    nombre TEXT NOT NULL, nit TEXT DEFAULT '', rupe TEXT DEFAULT '',
    tipo TEXT NOT NULL, orden INTEGER NOT NULL,
    representante TEXT DEFAULT '',
    dj_cumple INTEGER NOT NULL DEFAULT 1,
    borrones INTEGER NOT NULL DEFAULT 0,
    alternativas INTEGER NOT NULL DEFAULT 0,
    errores_json TEXT NOT NULL DEFAULT '[]',
    preferencias_json TEXT NOT NULL DEFAULT '[]',
    subsanacion_vencida INTEGER NOT NULL DEFAULT 0,
    override_estado TEXT, override_just TEXT,
    plazo_ofertado TEXT DEFAULT '',
    fecha_recepcion TEXT, hora_recepcion TEXT,
    UNIQUE (proceso_id, orden)
);

-- Formulario V-1: PRESENTÓ / NO PRESENTÓ por documento
CREATE TABLE IF NOT EXISTS verificacion_v1 (
    proponente_id INTEGER NOT NULL REFERENCES proponentes(id) ON DELETE CASCADE,
    codigo TEXT NOT NULL,
    presento INTEGER NOT NULL DEFAULT 0,
    firma TEXT NOT NULL DEFAULT 'NINGUNA' CHECK (firma IN ('DIGITAL','ESCANEADA','NINGUNA','NO_APLICA')),
    vigente INTEGER NOT NULL DEFAULT 1,
    subsanado INTEGER NOT NULL DEFAULT 0,
    observacion TEXT DEFAULT '', pagina INTEGER,
    PRIMARY KEY (proponente_id, codigo)
);

CREATE TABLE IF NOT EXISTS garantias (
    proponente_id INTEGER PRIMARY KEY REFERENCES proponentes(id) ON DELETE CASCADE,
    presentada INTEGER NOT NULL DEFAULT 0, tipo TEXT DEFAULT '', emisor TEXT DEFAULT '',
    monto REAL NOT NULL DEFAULT 0, vigente INTEGER NOT NULL DEFAULT 1, observacion TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS ofertas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    proponente_id INTEGER NOT NULL REFERENCES proponentes(id) ON DELETE CASCADE,
    unidad_id INTEGER REFERENCES unidades(id) ON DELETE CASCADE,   -- NULL = total del proceso
    descripcion TEXT DEFAULT '',
    cantidad REAL, precio_unitario REAL, total REAL
);

CREATE TABLE IF NOT EXISTS totales_declarados (
    proponente_id INTEGER NOT NULL REFERENCES proponentes(id) ON DELETE CASCADE,
    unidad_id INTEGER NOT NULL DEFAULT 0,       -- 0 = total del proceso
    numeral REAL, literal REAL, literal_texto TEXT DEFAULT '',
    PRIMARY KEY (proponente_id, unidad_id)
);

CREATE TABLE IF NOT EXISTS evaluacion_tecnica (
    proponente_id INTEGER NOT NULL REFERENCES proponentes(id) ON DELETE CASCADE,
    requisito_id INTEGER NOT NULL REFERENCES requisitos(id) ON DELETE CASCADE,
    resultado TEXT NOT NULL DEFAULT 'PENDIENTE' CHECK (resultado IN ('CUMPLE','NO CUMPLE','PENDIENTE')),
    puntaje REAL NOT NULL DEFAULT 0, mejora INTEGER NOT NULL DEFAULT 0,
    ofertado TEXT DEFAULT '', evidencia TEXT DEFAULT '', observacion TEXT DEFAULT '',
    sugerido TEXT DEFAULT '', confianza REAL, evaluado_por TEXT,
    PRIMARY KEY (proponente_id, requisito_id)
);

-- Resultados del último cálculo (instantánea)
CREATE TABLE IF NOT EXISTS resultados (
    proceso_id INTEGER NOT NULL REFERENCES procesos(id) ON DELETE CASCADE,
    unidad_id INTEGER NOT NULL, proponente_id INTEGER NOT NULL,
    puntaje_econ REAL, puntaje_tec REAL, puntaje_total REAL,
    precio_ajustado REAL, precio_ofertado REAL, orden INTEGER, estado TEXT, motivo TEXT,
    PRIMARY KEY (proceso_id, unidad_id, proponente_id)
);

CREATE TABLE IF NOT EXISTS decisiones (
    proceso_id INTEGER NOT NULL REFERENCES procesos(id) ON DELETE CASCADE,
    unidad_id INTEGER NOT NULL,
    tipo TEXT NOT NULL, proponente_id INTEGER, monto REAL, plazo TEXT,
    causal TEXT, fundamento TEXT, calculado TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    PRIMARY KEY (proceso_id, unidad_id)
);

CREATE TABLE IF NOT EXISTS informes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    proceso_id INTEGER NOT NULL REFERENCES procesos(id) ON DELETE CASCADE,
    version INTEGER NOT NULL, tipo TEXT NOT NULL CHECK (tipo IN ('DOCX','XLSX')),
    ruta TEXT, sha256 TEXT, generado_por TEXT,
    generado TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);

CREATE INDEX IF NOT EXISTS ix_prop_proc ON proponentes(proceso_id);
CREATE INDEX IF NOT EXISTS ix_req_proc ON requisitos(proceso_id);
CREATE INDEX IF NOT EXISTS ix_ofertas_prop ON ofertas(proponente_id);
CREATE INDEX IF NOT EXISTS ix_bit_fecha ON bitacora(fecha);
