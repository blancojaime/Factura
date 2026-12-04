-- =====================================================================================
--  SIGEP Consolida · Esquema SQLite (embebido, sin servidor)  ·  versión 1
--  Integridad referencial activa (PRAGMA foreign_keys=ON al abrir cada conexión).
-- =====================================================================================

-- ---------- 1. Administración institucional ----------
CREATE TABLE IF NOT EXISTS entidad (
    id               INTEGER PRIMARY KEY CHECK (id = 1),          -- registro único
    nombre           TEXT NOT NULL DEFAULT '',                     -- Gobierno Autónomo Municipal de ...
    codigo_sigep     TEXT NOT NULL DEFAULT '',
    gestion          INTEGER NOT NULL DEFAULT 2026,
    mae              TEXT NOT NULL DEFAULT '',                     -- Máxima Autoridad Ejecutiva
    cargo_mae        TEXT NOT NULL DEFAULT 'Máxima Autoridad Ejecutiva',
    resp_presupuesto TEXT NOT NULL DEFAULT '',
    resp_tesoreria   TEXT NOT NULL DEFAULT '',
    ciudad           TEXT NOT NULL DEFAULT '',
    logo_path        TEXT,
    actualizado      TEXT
);

CREATE TABLE IF NOT EXISTS libreta (                              -- cuentas corrientes fiscales y libretas
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    nro_cuenta  TEXT NOT NULL DEFAULT '',                          -- opcional: basta con el Nº de libreta y su denominación
    libreta     TEXT NOT NULL,
    banco       TEXT,
    fuente      TEXT,
    organismo   TEXT,
    descripcion TEXT,
    activa      INTEGER NOT NULL DEFAULT 1 CHECK (activa IN (0, 1)),   -- baja lógica
    UNIQUE (nro_cuenta, libreta)
);

CREATE TABLE IF NOT EXISTS programa_presupuestario (               -- programas (3 dígitos) con su denominación
    codigo       TEXT PRIMARY KEY,                                 -- '000', '001', '210'...
    denominacion TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS catalogo_fuente (fuente TEXT PRIMARY KEY, nombre TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS catalogo_organismo (organismo TEXT PRIMARY KEY, nombre TEXT NOT NULL);

-- alias de columnas confirmados por el usuario (motor de mapeo)
CREATE TABLE IF NOT EXISTS alias_columna (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    reporte        TEXT NOT NULL,
    campo          TEXT NOT NULL,
    alias_norm     TEXT NOT NULL,
    alias_original TEXT,
    creado         TEXT,
    UNIQUE (reporte, alias_norm)
);

-- ---------- 2. Procesos de consolidación (una corrida = un conjunto de reportes a una fecha de corte) ----------
CREATE TABLE IF NOT EXISTS proceso (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha_corte  TEXT NOT NULL,
    gestion      INTEGER,
    creado       TEXT NOT NULL,
    r1_archivo   TEXT, r7_archivo TEXT, r9_archivo TEXT, r10_archivo TEXT, ctrl_archivo TEXT,
    resumen_json TEXT
);

CREATE TABLE IF NOT EXISTS r1_ejecucion (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    proceso_id      INTEGER NOT NULL REFERENCES proceso(id) ON DELETE CASCADE,
    entidad TEXT, da TEXT, ue TEXT,
    cat_prg         TEXT NOT NULL,                 -- normalizada 000.0.001
    cat_prg_raw     TEXT,
    fte TEXT NOT NULL, org TEXT NOT NULL,
    objeto          TEXT NOT NULL,                 -- partida (texto: conserva ceros y puntos)
    desc_objeto     TEXT, grupo TEXT,
    pres_inicial REAL, mod_aprobadas REAL, pres_vigente REAL, preventivo REAL, compromiso REAL,
    devengado REAL, pagado REAL, saldo_por_pagar REAL, porcentaje REAL, saldo_devengar REAL
);

CREATE TABLE IF NOT EXISTS r7_catalogo (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    proceso_id   INTEGER NOT NULL REFERENCES proceso(id) ON DELETE CASCADE,
    entidad TEXT,
    cat_prg      TEXT NOT NULL, cat_prg_raw TEXT,
    desc_cat_prg TEXT,
    pres_inicial REAL, mod_aprobadas REAL, pres_vigente REAL, preventivo REAL, compromiso REAL,
    devengado REAL, pagado REAL, saldo_por_pagar REAL, porcentaje REAL, saldo_devengar REAL,
    UNIQUE (proceso_id, cat_prg)
);

CREATE TABLE IF NOT EXISTS r9_documento (                          -- 1 fila por documento C-31
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    proceso_id       INTEGER NOT NULL REFERENCES proceso(id) ON DELETE CASCADE,
    doc_seq          INTEGER NOT NULL,
    tipo_mov TEXT, regularizacion TEXT, entidad TEXT, da TEXT,
    n_prev INTEGER, n_com INTEGER, n_dev INTEGER, n_pag INTEGER, n_sec INTEGER, n_sip INTEGER DEFAULT 0,
    clave_c31        TEXT NOT NULL,                -- Nº Prev.Nº Com.Nº Dev.Nº Pag.Nº Sec.Nº SIP
    clase TEXT, sisin TEXT, sigade TEXT, sist TEXT, tipo_doc TEXT, nro_doc TEXT, nro_pago TEXT,
    fecha_aprobacion TEXT, fecha_firma TEXT,
    total_autorizado REAL, deducciones REAL, multas REAL, liquido_pagable REAL,
    estado TEXT, resumen TEXT,
    tot_doc_prev REAL, tot_doc_com REAL, tot_doc_dev REAL, tot_doc_pag REAL,
    UNIQUE (proceso_id, doc_seq),
    UNIQUE (proceso_id, clave_c31)
);

CREATE TABLE IF NOT EXISTS r9_detalle (                            -- 1 fila por línea de gasto del documento
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    documento_id   INTEGER NOT NULL REFERENCES r9_documento(id) ON DELETE CASCADE,
    fte TEXT, org TEXT, banco TEXT, cuenta TEXT, libreta TEXT,
    ue TEXT, prog TEXT, proy TEXT, act TEXT, cat_prg TEXT, objeto TEXT, ent_trans TEXT,
    imp_preventivo REAL, imp_compromiso REAL, imp_devengado REAL, imp_pago REAL
);

CREATE TABLE IF NOT EXISTS r10_pago (                              -- 1 fila por pago de Tesorería (PDF)
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    proceso_id    INTEGER NOT NULL REFERENCES proceso(id) ON DELETE CASCADE,
    pagina INTEGER, entidad TEXT, da TEXT, tipo_formulario TEXT,
    formulario TEXT, nro_cbte TEXT, nro_cbte_norm TEXT, tipo_cbte TEXT, clave_c31 TEXT,
    cod_banco TEXT, cuenta_origen TEXT, nro_pago TEXT, correlativo TEXT,
    tipo_doc_id TEXT, documento TEXT, nro_acreedor TEXT, beneficiario TEXT, cta_acreditar TEXT, glosa TEXT,
    fecha_gen_pago TEXT, fecha_anulacion TEXT, fecha_confirmacion TEXT, fecha_estado TEXT,
    total_autorizado REAL, total_liquido REAL, sin TEXT, estado TEXT,
    n_prev INTEGER, n_com INTEGER, n_dev INTEGER, n_pag INTEGER, n_sec INTEGER, n_sip INTEGER,
    es_sip INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS r8_cheque (                             -- 1 fila por cheque del Reporte 8 (grupos ACR y EGA)
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    proceso_id    INTEGER NOT NULL REFERENCES proceso(id) ON DELETE CASCADE,
    grupo TEXT, c31_original TEXT, clave_c31 TEXT, partida TEXT, nro_cheque TEXT, nro_recibo TEXT, beneficiario TEXT,
    fecha_emision TEXT, fecha_entregado TEXT, fecha_conciliacion TEXT, estado TEXT, importe REAL,
    documento TEXT, glosa TEXT, nro_sigep TEXT, nro_pago TEXT, fecha_impreso TEXT, fecha_anulado TEXT, modalidad TEXT
);

-- resultado del cruce R9 <-> R10 (clave C-31, con respaldo por Nro. Pago)
CREATE TABLE IF NOT EXISTS cruce_c31 (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    proceso_id       INTEGER NOT NULL REFERENCES proceso(id) ON DELETE CASCADE,
    r10_pago_id      INTEGER NOT NULL REFERENCES r10_pago(id) ON DELETE CASCADE,
    r9_documento_id  INTEGER REFERENCES r9_documento(id) ON DELETE SET NULL,
    metodo           TEXT NOT NULL,                -- C31 | NRO_PAGO | SIN_CRUCE
    motivo           TEXT,
    dif_monto        REAL
);

-- controles de auditoría (comparación con el PDF 'Devengado por Categoría Programática')
CREATE TABLE IF NOT EXISTS auditoria_control (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    proceso_id INTEGER NOT NULL REFERENCES proceso(id) ON DELETE CASCADE,
    control    TEXT NOT NULL, esperado TEXT, obtenido TEXT, ok INTEGER, detalle TEXT
);

-- ---------- 3. Preparado para la futura Tabla 11 (Contrataciones) ----------
CREATE TABLE IF NOT EXISTS contratacion_ref (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    clave_c31            TEXT,                     -- llave de enlace con r9_documento.clave_c31
    n_prev               INTEGER,                  -- llave alternativa (preventivo)
    nro_proceso          TEXT, modalidad TEXT, nro_contrato TEXT, proveedor TEXT, nit_proveedor TEXT,
    monto_contrato       REAL, fecha_contrato TEXT, observacion TEXT
);

-- ---------- Índices ----------
CREATE INDEX IF NOT EXISTS ix_r1_proc    ON r1_ejecucion (proceso_id, cat_prg);
CREATE INDEX IF NOT EXISTS ix_r9d_clave  ON r9_documento (proceso_id, clave_c31);
CREATE INDEX IF NOT EXISTS ix_r9d_pago   ON r9_documento (proceso_id, nro_pago);
CREATE INDEX IF NOT EXISTS ix_r9l_doc    ON r9_detalle (documento_id);
CREATE INDEX IF NOT EXISTS ix_r10_clave  ON r10_pago (proceso_id, clave_c31);
CREATE INDEX IF NOT EXISTS ix_r10_pago   ON r10_pago (proceso_id, nro_pago);
CREATE INDEX IF NOT EXISTS ix_cruce_proc ON cruce_c31 (proceso_id);
CREATE INDEX IF NOT EXISTS ix_contr_c31  ON contratacion_ref (clave_c31);

INSERT OR IGNORE INTO entidad (id) VALUES (1);
