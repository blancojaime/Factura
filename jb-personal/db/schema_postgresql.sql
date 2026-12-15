-- Esquema del Sistema de Gestión de Personal y Asistencia Municipal (postgresql)
-- Generado desde app/models.py (python -m app.cli ddl). No editar a mano.

CREATE TABLE audit_log (
	id SERIAL NOT NULL, 
	ts TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	usuario VARCHAR(60) NOT NULL, 
	accion VARCHAR(40) NOT NULL, 
	entidad VARCHAR(40) NOT NULL, 
	entidad_id VARCHAR(40) NOT NULL, 
	detalle TEXT NOT NULL, 
	hash_prev VARCHAR(64) NOT NULL, 
	hash VARCHAR(64) NOT NULL, 
	PRIMARY KEY (id)
);


CREATE TABLE backup_registro (
	id SERIAL NOT NULL, 
	ts TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL, 
	archivo VARCHAR(300) NOT NULL, 
	sha256 VARCHAR(64) NOT NULL, 
	bytes INTEGER NOT NULL, 
	usuario VARCHAR(60) NOT NULL, 
	tipo VARCHAR(15) NOT NULL, 
	PRIMARY KEY (id)
);


CREATE TABLE contrato_config (
	id SERIAL NOT NULL, 
	prefijo_principal VARCHAR(20) NOT NULL, 
	prefijo_adenda VARCHAR(20) NOT NULL, 
	dias_alerta INTEGER NOT NULL, 
	bloquear_exceso_gestion BOOLEAN NOT NULL, 
	entidad_nit VARCHAR(30) DEFAULT '' NOT NULL, 
	rep_nombre VARCHAR(150) DEFAULT '' NOT NULL, 
	rep_cargo VARCHAR(200) DEFAULT '' NOT NULL, 
	rep_facultad TEXT DEFAULT '' NOT NULL, 
	rpa_designacion TEXT DEFAULT '' NOT NULL, 
	PRIMARY KEY (id)
);


CREATE TABLE contrato_modelo (
	id SERIAL NOT NULL, 
	nombre VARCHAR(150) NOT NULL, 
	tipo VARCHAR(10) NOT NULL, 
	modalidad VARCHAR(20) NOT NULL, 
	adenda_nro INTEGER NOT NULL, 
	descripcion VARCHAR(300) NOT NULL, 
	archivo BYTEA NOT NULL, 
	nombre_archivo VARCHAR(200) NOT NULL, 
	version INTEGER NOT NULL, 
	activo BOOLEAN NOT NULL, 
	es_base BOOLEAN NOT NULL, 
	sha256 VARCHAR(64) NOT NULL, 
	creado_por VARCHAR(60) NOT NULL, 
	creado TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_cmodelo_tipo CHECK (tipo in ('PRINCIPAL','ADENDA')), 
	CONSTRAINT ck_cmodelo_mod CHECK (modalidad in ('EVENTUAL','CONSULTOR_LINEA','TODAS')), 
	UNIQUE (nombre)
);


CREATE TABLE correlativo (
	tipo VARCHAR(20) NOT NULL, 
	gestion INTEGER NOT NULL, 
	ultimo INTEGER NOT NULL, 
	PRIMARY KEY (tipo, gestion)
);


CREATE TABLE doc_requisito (
	id SERIAL NOT NULL, 
	nombre VARCHAR(200) NOT NULL, 
	descripcion VARCHAR(400) NOT NULL, 
	aplica_item BOOLEAN NOT NULL, 
	aplica_eventual BOOLEAN NOT NULL, 
	aplica_consultor BOOLEAN NOT NULL, 
	obligatorio BOOLEAN NOT NULL, 
	requiere_vencimiento BOOLEAN NOT NULL, 
	orden INTEGER NOT NULL, 
	activo BOOLEAN NOT NULL, 
	es_base BOOLEAN NOT NULL, 
	clave VARCHAR(20) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (nombre)
);


CREATE TABLE entidad (
	id SERIAL NOT NULL, 
	nombre VARCHAR(200) NOT NULL, 
	sigla VARCHAR(20) NOT NULL, 
	codigo_sigep VARCHAR(30) NOT NULL, 
	direccion VARCHAR(250) NOT NULL, 
	ciudad VARCHAR(100) NOT NULL, 
	mae_nombre VARCHAR(150) NOT NULL, 
	mae_cargo VARCHAR(150) NOT NULL, 
	rrhh_nombre VARCHAR(150) NOT NULL, 
	rrhh_cargo VARCHAR(150) NOT NULL, 
	aprobador_nombre VARCHAR(150) NOT NULL, 
	aprobador_cargo VARCHAR(150) NOT NULL, 
	prefijo_cite VARCHAR(40) NOT NULL, 
	reglamento_rip VARCHAR(200) NOT NULL, 
	escala_modo VARCHAR(10) NOT NULL, 
	factor_falta_planta NUMERIC(8, 2) NOT NULL, 
	factor_falta_consultor NUMERIC(8, 2) NOT NULL, 
	contar_salida_anticipada BOOLEAN NOT NULL, 
	tolerancia_cuenta_total BOOLEAN NOT NULL, 
	max_justificados_consultor NUMERIC(8, 2) NOT NULL, 
	tasa_afp NUMERIC(7, 4) NOT NULL, 
	tasa_patronal NUMERIC(7, 4) NOT NULL, 
	dias_mes_comercial INTEGER NOT NULL, 
	horas_jornada NUMERIC(8, 2) NOT NULL, 
	PRIMARY KEY (id)
);


CREATE TABLE escala_sancion (
	id SERIAL NOT NULL, 
	modo VARCHAR(10) NOT NULL, 
	desde INTEGER NOT NULL, 
	hasta INTEGER, 
	dias_descuento NUMERIC(8, 2) NOT NULL, 
	sancion VARCHAR(200) NOT NULL, 
	PRIMARY KEY (id)
);


CREATE TABLE feriado (
	fecha DATE NOT NULL, 
	descripcion VARCHAR(150) NOT NULL, 
	PRIMARY KEY (fecha)
);


CREATE TABLE horario (
	id SERIAL NOT NULL, 
	nombre VARCHAR(100) NOT NULL, 
	es_defecto BOOLEAN NOT NULL, 
	activo BOOLEAN NOT NULL, 
	tolerancia_min INTEGER NOT NULL, 
	umbral_grave_min INTEGER NOT NULL, 
	dias_laborables VARCHAR(7) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (nombre)
);


CREATE TABLE import_biometrico (
	id SERIAL NOT NULL, 
	archivo VARCHAR(250) NOT NULL, 
	sha256 VARCHAR(64) NOT NULL, 
	formato VARCHAR(20) NOT NULL, 
	usuario VARCHAR(60) NOT NULL, 
	fecha TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL, 
	leidas INTEGER NOT NULL, 
	nuevas INTEGER NOT NULL, 
	duplicadas INTEGER NOT NULL, 
	rechazadas INTEGER NOT NULL, 
	detalle_rechazo TEXT NOT NULL, 
	PRIMARY KEY (id)
);


CREATE TABLE instructivo (
	id SERIAL NOT NULL, 
	cite VARCHAR(60) NOT NULL, 
	gestion INTEGER NOT NULL, 
	correlativo INTEGER NOT NULL, 
	titulo VARCHAR(250) NOT NULL, 
	contenido TEXT NOT NULL, 
	fecha_emision DATE NOT NULL, 
	criterio TEXT NOT NULL, 
	estado VARCHAR(10) NOT NULL, 
	creado_por VARCHAR(60) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (cite)
);


CREATE TABLE licencia (
	id SERIAL NOT NULL, 
	primer_uso DATE NOT NULL, 
	codigo TEXT NOT NULL, 
	entidad VARCHAR(200) NOT NULL, 
	vence DATE, 
	activada TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (id)
);


CREATE TABLE memo_config (
	id SERIAL NOT NULL, 
	prefijo VARCHAR(60) NOT NULL, 
	encabezado TEXT NOT NULL, 
	lema VARCHAR(200) NOT NULL, 
	pie TEXT NOT NULL, 
	decreto_estructura VARCHAR(120) NOT NULL, 
	firmante_nombre VARCHAR(150) NOT NULL, 
	firmante_cargo VARCHAR(150) NOT NULL, 
	logo BYTEA, 
	logo_mime VARCHAR(40) NOT NULL, 
	PRIMARY KEY (id)
);


CREATE TABLE memo_plantilla (
	tipo VARCHAR(25) NOT NULL, 
	referencia VARCHAR(200) NOT NULL, 
	cuerpo TEXT NOT NULL, 
	PRIMARY KEY (tipo)
);


CREATE TABLE perfil_biometrico (
	id SERIAL NOT NULL, 
	nombre VARCHAR(80) NOT NULL, 
	marca VARCHAR(60) NOT NULL, 
	config TEXT NOT NULL, 
	creado_por VARCHAR(60) NOT NULL, 
	creado TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (nombre)
);


CREATE TABLE periodo (
	anio INTEGER NOT NULL, 
	mes INTEGER NOT NULL, 
	estado VARCHAR(10) NOT NULL, 
	procesado_en TIMESTAMP WITHOUT TIME ZONE, 
	cerrado_por VARCHAR(60) NOT NULL, 
	cerrado_en TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (anio, mes)
);


CREATE TABLE permiso_tipo (
	codigo VARCHAR(30) NOT NULL, 
	nombre VARCHAR(120) NOT NULL, 
	categoria VARCHAR(15) NOT NULL, 
	con_goce BOOLEAN NOT NULL, 
	max_dias NUMERIC(8, 2), 
	base_legal VARCHAR(200) NOT NULL, 
	PRIMARY KEY (codigo)
);


CREATE TABLE unidad_organizacional (
	id SERIAL NOT NULL, 
	nombre VARCHAR(200) NOT NULL, 
	codigo VARCHAR(30) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (nombre)
);


CREATE TABLE usuario (
	id SERIAL NOT NULL, 
	username VARCHAR(60) NOT NULL, 
	nombre VARCHAR(150) NOT NULL, 
	password_hash VARCHAR(200) NOT NULL, 
	rol VARCHAR(10) NOT NULL, 
	activo BOOLEAN NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (username)
);


CREATE TABLE empleado (
	id SERIAL NOT NULL, 
	codigo VARCHAR(30) NOT NULL, 
	ci VARCHAR(20) NOT NULL, 
	complemento VARCHAR(5) NOT NULL, 
	expedido VARCHAR(4) NOT NULL, 
	nombres VARCHAR(120) NOT NULL, 
	apellidos VARCHAR(120) NOT NULL, 
	cargo VARCHAR(200) NOT NULL, 
	unidad_id INTEGER, 
	horario_id INTEGER, 
	nro_cua VARCHAR(20) NOT NULL, 
	activo BOOLEAN NOT NULL, 
	creado TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL, 
	domicilio VARCHAR(250) DEFAULT '' NOT NULL, 
	profesion VARCHAR(150) DEFAULT '' NOT NULL, 
	telefono VARCHAR(40) DEFAULT '' NOT NULL, 
	correo VARCHAR(150) DEFAULT '' NOT NULL, 
	nacionalidad VARCHAR(60) DEFAULT 'Boliviana' NOT NULL, 
	estado_civil VARCHAR(30) DEFAULT '' NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (ci, complemento), 
	UNIQUE (codigo), 
	FOREIGN KEY(unidad_id) REFERENCES unidad_organizacional (id), 
	FOREIGN KEY(horario_id) REFERENCES horario (id)
);

CREATE INDEX ix_empleado_ci ON empleado (ci);

CREATE TABLE marca (
	id SERIAL NOT NULL, 
	lote_id INTEGER NOT NULL, 
	identificador VARCHAR(30) NOT NULL, 
	fecha_hora TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	tipo_evento VARCHAR(40) NOT NULL, 
	metodo VARCHAR(40) NOT NULL, 
	dispositivo VARCHAR(60) NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_marca UNIQUE (identificador, fecha_hora, dispositivo), 
	FOREIGN KEY(lote_id) REFERENCES import_biometrico (id)
);

CREATE INDEX ix_marca_fecha ON marca (fecha_hora);
CREATE INDEX ix_marca_identificador ON marca (identificador);

CREATE TABLE turno (
	id SERIAL NOT NULL, 
	horario_id INTEGER NOT NULL, 
	orden INTEGER NOT NULL, 
	nombre VARCHAR(30) NOT NULL, 
	hora_entrada TIME WITHOUT TIME ZONE NOT NULL, 
	hora_salida TIME WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (horario_id, orden), 
	FOREIGN KEY(horario_id) REFERENCES horario (id) ON DELETE CASCADE
);


CREATE TABLE ajuste (
	id SERIAL NOT NULL, 
	anio INTEGER NOT NULL, 
	mes INTEGER NOT NULL, 
	empleado_id INTEGER NOT NULL, 
	tipo VARCHAR(10) NOT NULL, 
	concepto VARCHAR(200) NOT NULL, 
	monto NUMERIC(14, 2) NOT NULL, 
	referencia VARCHAR(100) NOT NULL, 
	estado VARCHAR(10) NOT NULL, 
	creado_por VARCHAR(60) NOT NULL, 
	creado TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_ajuste_tipo CHECK (tipo in ('MULTA','DESCUENTO')), 
	CONSTRAINT ck_ajuste_estado CHECK (estado in ('ACTIVO','ANULADO')), 
	FOREIGN KEY(empleado_id) REFERENCES empleado (id)
);

CREATE INDEX ix_ajuste_periodo ON ajuste (anio, mes, empleado_id);

CREATE TABLE contrato (
	id SERIAL NOT NULL, 
	empleado_id INTEGER NOT NULL, 
	modalidad VARCHAR(20) NOT NULL, 
	partida VARCHAR(10) NOT NULL, 
	haber_basico NUMERIC(14, 2) NOT NULL, 
	bono_antiguedad NUMERIC(14, 2) NOT NULL, 
	rc_iva NUMERIC(14, 2) NOT NULL, 
	aplica_aporte BOOLEAN NOT NULL, 
	tasa_afp NUMERIC(7, 4), 
	tasa_patronal NUMERIC(7, 4), 
	fecha_inicio DATE NOT NULL, 
	fecha_fin DATE, 
	fecha_baja DATE, 
	causal_baja VARCHAR(40) NOT NULL, 
	nro_documento VARCHAR(60) NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_contrato_modalidad CHECK (modalidad in ('PERMANENTE','EVENTUAL','CONSULTOR_LINEA')), 
	FOREIGN KEY(empleado_id) REFERENCES empleado (id)
);

CREATE INDEX ix_contrato_emp_inicio ON contrato (empleado_id, fecha_inicio);

CREATE TABLE doc_personal (
	id SERIAL NOT NULL, 
	empleado_id INTEGER NOT NULL, 
	requisito_id INTEGER NOT NULL, 
	estado VARCHAR(10) NOT NULL, 
	fecha_entrega DATE, 
	folio VARCHAR(40) NOT NULL, 
	observacion VARCHAR(300) NOT NULL, 
	vence DATE, 
	archivo BYTEA, 
	nombre_archivo VARCHAR(200) NOT NULL, 
	mime VARCHAR(40) NOT NULL, 
	tamano INTEGER NOT NULL, 
	sha256 VARCHAR(64) NOT NULL, 
	actualizado_por VARCHAR(60) NOT NULL, 
	actualizado TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_doc_personal UNIQUE (empleado_id, requisito_id), 
	CONSTRAINT ck_docp_estado CHECK (estado in ('ENTREGADO','NO_APLICA')), 
	FOREIGN KEY(empleado_id) REFERENCES empleado (id), 
	FOREIGN KEY(requisito_id) REFERENCES doc_requisito (id)
);


CREATE TABLE instructivo_destinatario (
	id SERIAL NOT NULL, 
	instructivo_id INTEGER NOT NULL, 
	empleado_id INTEGER NOT NULL, 
	notificacion VARCHAR(12) NOT NULL, 
	fecha_notificacion TIMESTAMP WITHOUT TIME ZONE, 
	observacion VARCHAR(250) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (instructivo_id, empleado_id), 
	FOREIGN KEY(instructivo_id) REFERENCES instructivo (id) ON DELETE CASCADE, 
	FOREIGN KEY(empleado_id) REFERENCES empleado (id)
);


CREATE TABLE memorandum (
	id SERIAL NOT NULL, 
	tipo VARCHAR(25) NOT NULL, 
	estado VARCHAR(10) NOT NULL, 
	cite VARCHAR(100) NOT NULL, 
	gestion INTEGER, 
	correlativo INTEGER, 
	fecha DATE NOT NULL, 
	fecha_efectiva DATE NOT NULL, 
	empleado_id INTEGER, 
	destinatario VARCHAR(200) NOT NULL, 
	destinatario_ci VARCHAR(40) NOT NULL, 
	cargo VARCHAR(250) NOT NULL, 
	referencia VARCHAR(300) NOT NULL, 
	datos TEXT NOT NULL, 
	cuerpo TEXT NOT NULL, 
	firmante_nombre VARCHAR(150) NOT NULL, 
	firmante_cargo VARCHAR(150) NOT NULL, 
	efecto_aplicado VARCHAR(200) NOT NULL, 
	recibido_fecha DATE, 
	recibido_por VARCHAR(150) NOT NULL, 
	motivo_anulacion VARCHAR(300) NOT NULL, 
	creado_por VARCHAR(60) NOT NULL, 
	creado TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL, 
	emitido_por VARCHAR(60) NOT NULL, 
	emitido_en TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_memo_tipo CHECK (tipo in ('DESIGNACION','ACEPTACION_RENUNCIA','AGRADECIMIENTO')), 
	CONSTRAINT ck_memo_estado CHECK (estado in ('BORRADOR','EMITIDO','ANULADO')), 
	CONSTRAINT uq_memo_correlativo UNIQUE (gestion, correlativo), 
	FOREIGN KEY(empleado_id) REFERENCES empleado (id)
);

CREATE INDEX ix_memo_gestion ON memorandum (gestion, correlativo);

CREATE TABLE permiso (
	id SERIAL NOT NULL, 
	nro_boleta VARCHAR(40) NOT NULL, 
	empleado_id INTEGER NOT NULL, 
	tipo_codigo VARCHAR(30) NOT NULL, 
	fecha_desde DATE NOT NULL, 
	fecha_hasta DATE NOT NULL, 
	hora_desde TIME WITHOUT TIME ZONE, 
	hora_hasta TIME WITHOUT TIME ZONE, 
	motivo TEXT NOT NULL, 
	doc_respaldo VARCHAR(200) NOT NULL, 
	estado VARCHAR(10) NOT NULL, 
	autorizado_por VARCHAR(150) NOT NULL, 
	gestion_vacacion VARCHAR(15) NOT NULL, 
	saldo_vacacion VARCHAR(40) NOT NULL, 
	creado_por VARCHAR(60) NOT NULL, 
	creado TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_permiso_estado CHECK (estado in ('PENDIENTE','APROBADO','RECHAZADO','ANULADO')), 
	UNIQUE (nro_boleta), 
	FOREIGN KEY(empleado_id) REFERENCES empleado (id), 
	FOREIGN KEY(tipo_codigo) REFERENCES permiso_tipo (codigo)
);

CREATE INDEX ix_permiso_emp_fecha ON permiso (empleado_id, fecha_desde, fecha_hasta);

CREATE TABLE asistencia_dia (
	id SERIAL NOT NULL, 
	empleado_id INTEGER NOT NULL, 
	fecha DATE NOT NULL, 
	estado VARCHAR(25) NOT NULL, 
	marcas VARCHAR(120) NOT NULL, 
	min_retraso INTEGER NOT NULL, 
	nro_retrasos INTEGER NOT NULL, 
	min_salida_anticipada INTEGER NOT NULL, 
	falta NUMERIC(8, 2) NOT NULL, 
	justificado NUMERIC(8, 2) NOT NULL, 
	justificado_sin_goce NUMERIC(8, 2) NOT NULL, 
	parcial NUMERIC(8, 2) DEFAULT 0 NOT NULL, 
	parcial_sin_goce NUMERIC(8, 2) DEFAULT 0 NOT NULL, 
	categoria_just VARCHAR(15) NOT NULL, 
	permiso_id INTEGER, 
	observacion VARCHAR(250) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (empleado_id, fecha), 
	FOREIGN KEY(empleado_id) REFERENCES empleado (id), 
	FOREIGN KEY(permiso_id) REFERENCES permiso (id)
);

CREATE INDEX ix_asis_fecha ON asistencia_dia (fecha);

CREATE TABLE contrato_doc (
	id SERIAL NOT NULL, 
	tipo VARCHAR(10) NOT NULL, 
	estado VARCHAR(10) NOT NULL, 
	codigo VARCHAR(60), 
	serie VARCHAR(20) NOT NULL, 
	gestion INTEGER, 
	correlativo INTEGER, 
	principal_id INTEGER, 
	nro_adenda INTEGER, 
	empleado_id INTEGER NOT NULL, 
	contrato_id INTEGER, 
	modalidad VARCHAR(20) NOT NULL, 
	cargo VARCHAR(250) NOT NULL, 
	unidad VARCHAR(200) NOT NULL, 
	partida VARCHAR(10) NOT NULL, 
	monto NUMERIC(14, 2) NOT NULL, 
	fecha_inicio DATE NOT NULL, 
	plazo_valor INTEGER NOT NULL, 
	plazo_unidad VARCHAR(6) NOT NULL, 
	fecha_fin DATE NOT NULL, 
	fecha_fin_anterior DATE, 
	fecha_suscripcion DATE NOT NULL, 
	modelo_id INTEGER, 
	modelo_nombre VARCHAR(150) NOT NULL, 
	modelo_version INTEGER NOT NULL, 
	objeto TEXT NOT NULL, 
	datos TEXT NOT NULL, 
	advertencias TEXT NOT NULL, 
	motivo_anulacion VARCHAR(300) NOT NULL, 
	creado_por VARCHAR(60) NOT NULL, 
	creado TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL, 
	emitido_por VARCHAR(60) NOT NULL, 
	emitido_en TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_cdoc_tipo CHECK (tipo in ('PRINCIPAL','ADENDA')), 
	CONSTRAINT ck_cdoc_estado CHECK (estado in ('BORRADOR','EMITIDO','ANULADO')), 
	CONSTRAINT ck_cdoc_unidad CHECK (plazo_unidad in ('MESES','DIAS')), 
	CONSTRAINT uq_cdoc_codigo UNIQUE (codigo), 
	FOREIGN KEY(principal_id) REFERENCES contrato_doc (id), 
	FOREIGN KEY(empleado_id) REFERENCES empleado (id), 
	FOREIGN KEY(contrato_id) REFERENCES contrato (id), 
	FOREIGN KEY(modelo_id) REFERENCES contrato_modelo (id)
);

CREATE INDEX ix_cdoc_emp ON contrato_doc (empleado_id, fecha_inicio);

CREATE TABLE liquidacion (
	id SERIAL NOT NULL, 
	anio INTEGER NOT NULL, 
	mes INTEGER NOT NULL, 
	empleado_id INTEGER NOT NULL, 
	contrato_id INTEGER NOT NULL, 
	modalidad VARCHAR(20) NOT NULL, 
	haber_basico NUMERIC(14, 2) NOT NULL, 
	dias_trabajados NUMERIC(8, 2) NOT NULL, 
	bono_antiguedad NUMERIC(14, 2) NOT NULL, 
	total_ganado NUMERIC(14, 2) NOT NULL, 
	aporte_laboral NUMERIC(14, 2) NOT NULL, 
	aporte_patronal NUMERIC(14, 2) NOT NULL, 
	rc_iva NUMERIC(14, 2) NOT NULL, 
	dias_laborables NUMERIC(8, 2) NOT NULL, 
	dias_asistidos NUMERIC(8, 2) NOT NULL, 
	faltas NUMERIC(8, 2) NOT NULL, 
	min_retraso INTEGER NOT NULL, 
	nro_retrasos INTEGER NOT NULL, 
	dias_justificados NUMERIC(8, 2) NOT NULL, 
	dias_desc_faltas NUMERIC(8, 2) NOT NULL, 
	dias_desc_atrasos NUMERIC(8, 2) NOT NULL, 
	dias_desc_sin_goce NUMERIC(8, 2) NOT NULL, 
	dias_desc_exceso_consultor NUMERIC(8, 2) NOT NULL, 
	desc_faltas NUMERIC(14, 2) NOT NULL, 
	desc_atrasos NUMERIC(14, 2) NOT NULL, 
	desc_otros NUMERIC(14, 2) NOT NULL, 
	desc_multas NUMERIC(14, 2) DEFAULT 0 NOT NULL, 
	horas_permiso NUMERIC(8, 2) DEFAULT 0 NOT NULL, 
	dias_descuento NUMERIC(8, 2) NOT NULL, 
	desc_asistencia NUMERIC(14, 2) NOT NULL, 
	total_descuentos NUMERIC(14, 2) NOT NULL, 
	liquido_pagable NUMERIC(14, 2) NOT NULL, 
	sancion VARCHAR(200) NOT NULL, 
	observacion VARCHAR(400) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (anio, mes, empleado_id), 
	FOREIGN KEY(empleado_id) REFERENCES empleado (id), 
	FOREIGN KEY(contrato_id) REFERENCES contrato (id)
);


-- Inalterabilidad de la bitácora y de las marcas biométricas (SAFCO)
CREATE OR REPLACE FUNCTION gam_inalterable() RETURNS trigger AS $$ BEGIN RAISE EXCEPTION 'registro inalterable'; END; $$ LANGUAGE plpgsql;
DROP TRIGGER IF EXISTS audit_no_mod ON audit_log;
CREATE TRIGGER audit_no_mod BEFORE UPDATE OR DELETE ON audit_log FOR EACH ROW EXECUTE FUNCTION gam_inalterable();
DROP TRIGGER IF EXISTS marca_no_upd ON marca;
CREATE TRIGGER marca_no_upd BEFORE UPDATE ON marca FOR EACH ROW EXECUTE FUNCTION gam_inalterable();
