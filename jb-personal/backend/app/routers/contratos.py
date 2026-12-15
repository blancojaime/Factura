from __future__ import annotations

import hashlib
import io
import json
from datetime import date

import docx
from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import ContratoDoc, ContratoModelo, Usuario
from ..reports import contratos_pdf
from ..security import ESCRIBE, LEE
from ..services import contratos as svc
from ..services.proceso import ReglaNegocio
from .deps import disposicion, log, reprocesar

router = APIRouter(prefix="/api", tags=["contratos"])

VARIABLES = {
    "ENTIDAD": "Nombre de la entidad", "ENTIDAD_SIGLA": "Sigla", "CIUDAD": "Ciudad", "DIRECCION_ENTIDAD": "Dirección de la entidad", "MAE_NOMBRE": "Máxima autoridad ejecutiva", "MAE_CARGO": "Cargo de la MAE",
    "RRHH_NOMBRE": "Responsable de RR.HH.", "RRHH_CARGO": "Cargo del responsable de RR.HH.", "CODIGO": "Código de este documento (se asigna al emitir)", "CODIGO_CONTRATO": "Código del contrato principal",
    "TIPO_DOCUMENTO": "Título: «CONTRATO … » o «ADENDA N° n»", "TIPO_CONTRATO_PRINCIPAL": "Título del contrato principal", "MODALIDAD_TEXTO": "«personal eventual» / «consultor individual de línea»",
    "BASE_LEGAL": "Normas aplicables según la modalidad", "CONCEPTO_PAGO": "«haber» (eventual) / «honorario» (consultor)", "NRO_ADENDA": "Número de la adenda", "ADENDA_ORDINAL": "primera, segunda…",
    "ADENDAS_ANTERIORES": "Adendas anteriores y su vigencia", "NOMBRE_COMPLETO": "Nombre del contratado (mayúsculas)", "NOMBRES": "Nombres", "APELLIDOS": "Apellidos", "CI": "C.I. con complemento",
    "EXPEDIDO": "Expedido en", "NACIONALIDAD": "Nacionalidad", "ESTADO_CIVIL": "Estado civil", "PROFESION": "Profesión", "DOMICILIO": "Domicilio", "TELEFONO": "Teléfono", "CORREO": "Correo",
    "CARGO": "Cargo o servicio", "UNIDAD": "Unidad organizacional", "PARTIDA": "Partida presupuestaria", "OBJETO": "Objeto del contrato", "SUPERVISOR": "Supervisor / fiscal de servicio", "FUNCIONES": "Funciones",
    "MONTO_MENSUAL": "Haber u honorario mensual (1.234,00)", "MONTO_LITERAL": "Monto mensual en letras", "MONTO_TOTAL": "Monto total del plazo", "MONTO_TOTAL_LITERAL": "Monto total en letras",
    "PLAZO_VALOR": "Número del plazo", "PLAZO_UNIDAD": "meses / días", "PLAZO_TEXTO": "«seis (6) meses»", "FECHA_INICIO": "Inicio en palabras", "FECHA_FIN": "Fin en palabras (calculada)",
    "FECHA_INICIO_CORTA": "Inicio dd/mm/aaaa", "FECHA_FIN_CORTA": "Fin dd/mm/aaaa", "FECHA_SUSCRIPCION": "Fecha de suscripción en palabras", "GESTION": "Año de la gestión",
    "FECHA_FIN_ANTERIOR": "(adenda) fin que se amplía", "NUEVA_FECHA_FIN": "(adenda) nueva fecha de fin", "FECHA_CONTRATO_PRINCIPAL": "Suscripción del contrato principal",
    "FECHA_INICIO_CONTRATO_PRINCIPAL": "Inicio del contrato principal", "PLAZO_TOTAL_DIAS": "Días desde el inicio del principal hasta este fin",
}


VARIABLES.update({
    "ENTIDAD_NIT": "NIT de la entidad (Códigos y alertas)", "REPRESENTANTE_NOMBRE": "Representante legal que suscribe", "REPRESENTANTE_CARGO": "Cargo del representante legal",
    "RPA_DESIGNACION": "Designación del Responsable del Proceso de Contratación (RPA)", "CARGO_MAYUS": "Cargo en mayúsculas", "NRO_ADENDA_2D": "N° de la modificación con 2 dígitos (01)",
    "FECHA_CONTRATO_PRINCIPAL_CORTA": "Suscripción del contrato principal dd/mm/aaaa", "FECHA_FIN_PRINCIPAL": "Fin del plazo original del contrato principal",
    "FECHA_FIN_PRINCIPAL_CORTA": "Fin del plazo original dd/mm/aaaa", "FECHA_FIN_ANTERIOR_CORTA": "(adenda) fin vigente que se amplía, dd/mm/aaaa",
    "PLAZO_AMPLIADO_TEXTO": "(adenda N°2+) «, plazo ampliado por el Contrato modificatorio 1 hasta el …»", "CODIGO_PROCESO_PRINCIPAL": "Código del proceso del contrato principal",
    **{k: v[0] for k, v in svc.CAMPOS.items()},
})


class Nuevo(BaseModel):
    ci: str = Field(min_length=3, max_length=20)
    complemento: str = ""
    expedido: str = ""
    nombres: str = Field(min_length=1, max_length=120)
    apellidos: str = Field(min_length=1, max_length=120)
    cargo: str = ""
    codigo: str = ""
    domicilio: str = ""
    profesion: str = ""
    telefono: str = ""
    correo: str = ""
    nacionalidad: str = "Boliviana"
    estado_civil: str = ""


class DocIn(BaseModel):
    tipo: str = "PRINCIPAL"
    principal_id: int | None = None
    empleado_id: int | None = None
    empleado_nuevo: Nuevo | None = None
    modalidad: str | None = None
    cargo: str | None = None
    unidad: str | None = None
    partida: str | None = None
    monto: float | None = None
    fecha_inicio: date | None = None
    plazo_valor: int | None = Field(default=None, ge=1, le=600)
    plazo_unidad: str | None = Field(default=None, pattern="^(MESES|DIAS)$")
    fecha_fin: date | None = None
    fecha_suscripcion: date | None = None
    objeto: str | None = None
    modelo_id: int | None = None
    datos: dict = {}


def _d(c: ContratoDoc, db: Session, detalle=False):
    r = {"id": c.id, "tipo": c.tipo, "estado": c.estado, "codigo": c.codigo, "nro_adenda": c.nro_adenda, "principal_id": c.principal_id, "empleado_id": c.empleado_id,
         "empleado": c.empleado.nombre_completo, "ci": c.empleado.ci_completo, "modalidad": c.modalidad, "cargo": c.cargo, "unidad": c.unidad, "partida": c.partida, "monto": float(c.monto),
         "fecha_inicio": c.fecha_inicio.isoformat(), "plazo_valor": c.plazo_valor, "plazo_unidad": c.plazo_unidad, "fecha_fin": c.fecha_fin.isoformat(),
         "fecha_suscripcion": c.fecha_suscripcion.isoformat(), "modelo_id": c.modelo_id, "modelo_nombre": c.modelo_nombre, "modelo_version": c.modelo_version,
         "plazo_texto": svc.plazo_texto(c.plazo_valor, c.plazo_unidad), "advertencias": json.loads(c.advertencias or "[]")}
    if detalle:
        r.update({"objeto": c.objeto, "datos": json.loads(c.datos or "{}"), "fecha_fin_anterior": c.fecha_fin_anterior.isoformat() if c.fecha_fin_anterior else None,
                  "motivo_anulacion": c.motivo_anulacion, "codigo_previsto": svc.proximo_codigo(db, c) if c.estado == "BORRADOR" else c.codigo, "monto_literal": svc.monto_literal(c.monto)})
        if c.tipo == "PRINCIPAL":
            r["fin_vigente"] = svc.fin_vigente(db, c).isoformat()
            r["adendas"] = [_d(a, db) for a in db.execute(select(ContratoDoc).where(ContratoDoc.principal_id == c.id).order_by(ContratoDoc.nro_adenda, ContratoDoc.id)).scalars().unique()]
    return r


def _get(db, cid) -> ContratoDoc:
    c = db.get(ContratoDoc, cid)
    if not c:
        raise HTTPException(404, "Documento no encontrado")
    return c


@router.get("/contratos-doc/variables")
def variables(u: Usuario = Depends(LEE)):
    return [{"nombre": k, "descripcion": v} for k, v in VARIABLES.items()]


class Calc(BaseModel):
    fecha_inicio: date
    plazo_valor: int | None = Field(default=None, ge=1, le=600)
    plazo_unidad: str = "MESES"
    fecha_fin: date | None = None


@router.post("/contratos-doc/calcular-fin")
def calcular(d: Calc, u: Usuario = Depends(LEE)):
    """Vista previa: calcula la fecha de fin (o el plazo, si se da la fecha de fin)."""
    if d.fecha_fin and not d.plazo_valor:
        v, un = svc.plazo_desde_fin(d.fecha_inicio, d.fecha_fin)
    elif d.plazo_valor:
        v, un = d.plazo_valor, d.plazo_unidad
    else:
        raise HTTPException(422, "Indique el plazo o la fecha de fin")
    fin = svc.calcular_fin(d.fecha_inicio, v, un)
    return {"fecha_fin": fin.isoformat(), "plazo_valor": v, "plazo_unidad": un, "plazo_texto": svc.plazo_texto(v, un), "excede_gestion": fin.year != d.fecha_inicio.year,
            "dias": (fin - d.fecha_inicio).days + 1}


@router.get("/contratos-doc/campos")
def campos(u: Usuario = Depends(LEE)):
    """Datos del proceso de contratación que se piden por documento (los usan los modelos de la entidad)."""
    return [{"clave": k, "etiqueta": v[0], "ambito": v[1], "multilinea": v[2], "defecto": v[3]} for k, v in svc.CAMPOS.items()]


@router.get("/contratos-doc/vencimientos")
def vencimientos(u: Usuario = Depends(LEE), db: Session = Depends(get_db)):
    return svc.vencimientos(db)


@router.get("/contratos-doc/reporte-resumen.pdf")
def resumen_pdf(gestion: int | None = None, modalidad: str = "", estado: str = "", u: Usuario = Depends(LEE), db: Session = Depends(get_db)):
    data = contratos_pdf.pdf(db, gestion, modalidad, estado)
    return Response(data, media_type="application/pdf", headers={"Content-Disposition": disposicion(f"Resumen_Contratos_y_Adendas{"_" + str(gestion) if gestion else ""}.pdf", "attachment")})


@router.get("/contratos-doc")
def listar(gestion: int | None = None, modalidad: str = "", estado: str = "", tipo: str = "", q: str = "", u: Usuario = Depends(LEE), db: Session = Depends(get_db)):
    out = []
    for c in contratos_pdf.reunir(db, gestion, modalidad, estado):
        if tipo and c.tipo != tipo:
            continue
        if q and q.lower() not in f"{c.codigo or ''} {c.empleado.nombre_completo} {c.empleado.ci} {c.cargo}".lower():
            continue
        out.append(_d(c, db))
    return out


@router.get("/contratos-doc/{cid}")
def ver(cid: int, u: Usuario = Depends(LEE), db: Session = Depends(get_db)):
    return _d(_get(db, cid), db, True)


def _datos(d: DocIn) -> dict:
    x = d.model_dump(exclude_none=True)
    for k in ("fecha_inicio", "fecha_fin", "fecha_suscripcion"):
        if k in x:
            x[k] = x[k].isoformat()
    return x


@router.post("/contratos-doc")
def crear(d: DocIn, u: Usuario = Depends(ESCRIBE), db: Session = Depends(get_db)):
    try:
        c = svc.crear_borrador(db, _datos(d), u.username)
    except ReglaNegocio:
        db.rollback()
        raise
    db.commit()
    return _d(c, db, True)


@router.put("/contratos-doc/{cid}")
def editar(cid: int, d: DocIn, u: Usuario = Depends(ESCRIBE), db: Session = Depends(get_db)):
    c = _get(db, cid)
    try:
        svc.editar_borrador(db, c, _datos(d), u.username)
    except ReglaNegocio:
        db.rollback()
        raise
    db.commit()
    return _d(c, db, True)


@router.delete("/contratos-doc/{cid}")
def borrar(cid: int, u: Usuario = Depends(ESCRIBE), db: Session = Depends(get_db)):
    c = _get(db, cid)
    if c.estado != "BORRADOR":
        raise HTTPException(409, "Solo se eliminan borradores; un documento emitido se anula (el código no se reutiliza)")
    log(db, u, "ELIMINAR_CONTRATO_DOC", "contrato_doc", c.id, {"tipo": c.tipo})
    db.delete(c)
    db.commit()
    return {"ok": True}


@router.post("/contratos-doc/{cid}/emitir")
def emitir(cid: int, u: Usuario = Depends(ESCRIBE), db: Session = Depends(get_db)):
    c = _get(db, cid)
    try:
        svc.emitir(db, c, u.username)
        meses = []
        y, m = c.fecha_inicio.year, c.fecha_inicio.month
        while (y, m) <= (c.fecha_fin.year, c.fecha_fin.month) and len(meses) < 36:
            meses.append(date(y, m, 1))
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)
        reprocesar(db, u, meses)
    except ReglaNegocio:
        db.rollback()
        raise
    db.commit()
    return _d(c, db, True)


class AnularIn(BaseModel):
    motivo: str


@router.post("/contratos-doc/{cid}/anular")
def anular(cid: int, d: AnularIn, u: Usuario = Depends(ESCRIBE), db: Session = Depends(get_db)):
    c = _get(db, cid)
    try:
        svc.anular(db, c, d.motivo, u.username)
        reprocesar(db, u, [c.fecha_inicio, c.fecha_fin])
    except ReglaNegocio:
        db.rollback()
        raise
    db.commit()
    return _d(c, db, True)


@router.get("/contratos-doc/{cid}/docx")
def descargar(cid: int, u: Usuario = Depends(LEE), db: Session = Depends(get_db)):
    c = _get(db, cid)
    try:
        data = svc.elaborar_docx(db, c)
    except ReglaNegocio as e:
        raise HTTPException(422, str(e))
    nombre = (c.codigo or f"borrador-{c.id}").replace("/", "-")
    return Response(data, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    headers={"Content-Disposition": disposicion(f"{("Contrato" if c.tipo == "PRINCIPAL" else "Adenda")}_{nombre}.docx", "attachment")})


# ------------------------------------------------------------------ modelos .docx
def _m(m: ContratoModelo, db: Session):
    usados = db.scalar(select(func.count(ContratoDoc.id)).where(ContratoDoc.modelo_id == m.id)) or 0
    return {"id": m.id, "nombre": m.nombre, "tipo": m.tipo, "modalidad": m.modalidad, "adenda_nro": m.adenda_nro, "descripcion": m.descripcion, "version": m.version,
            "activo": m.activo, "es_base": m.es_base, "nombre_archivo": m.nombre_archivo, "sha256": m.sha256, "usados": usados, "bytes": len(m.archivo)}


def _validar_docx(data: bytes) -> list[str]:
    if len(data) > 5 * 1024 * 1024:
        raise HTTPException(413, "El modelo no debe superar 5 MB")
    if not data.startswith(b"PK"):
        raise HTTPException(422, "El archivo debe ser un documento Word (.docx)")
    try:
        docx.Document(io.BytesIO(data))
        return svc.marcadores(data)
    except Exception:
        raise HTTPException(422, "No se pudo leer el .docx (¿está dañado o es un .doc antiguo?). Guárdelo como «Documento de Word (.docx)»")


def _analisis(marc: list[str]):
    desconocidos = [x for x in marc if x not in VARIABLES]
    return {"marcadores": marc, "desconocidos": desconocidos}


@router.get("/contrato-modelos")
def modelos(u: Usuario = Depends(LEE), db: Session = Depends(get_db)):
    return [_m(m, db) for m in db.execute(select(ContratoModelo).order_by(ContratoModelo.tipo.desc(), ContratoModelo.id)).scalars()]


@router.post("/contrato-modelos")
async def subir_modelo(nombre: str = Form(...), tipo: str = Form(...), modalidad: str = Form("TODAS"), adenda_nro: int = Form(0), descripcion: str = Form(""),
                       archivo: UploadFile = File(...), u: Usuario = Depends(ESCRIBE), db: Session = Depends(get_db)):
    if tipo not in ("PRINCIPAL", "ADENDA") or modalidad not in ("EVENTUAL", "CONSULTOR_LINEA", "TODAS") or adenda_nro not in (0, 1, 2) or len(nombre.strip()) < 3:
        raise HTTPException(422, "Datos del modelo inválidos")
    data = await archivo.read()
    marc = _validar_docx(data)
    if db.execute(select(ContratoModelo).where(ContratoModelo.nombre == nombre.strip())).scalars().first():
        raise HTTPException(409, "Ya existe un modelo con ese nombre (use «Reemplazar archivo» para una nueva versión)")
    m = ContratoModelo(nombre=nombre.strip(), tipo=tipo, modalidad=modalidad, adenda_nro=adenda_nro if tipo == "ADENDA" else 0, descripcion=descripcion[:300], archivo=data,
                       nombre_archivo=(archivo.filename or "modelo.docx")[:200], sha256=hashlib.sha256(data).hexdigest(), creado_por=u.username)
    db.add(m)
    db.flush()
    log(db, u, "SUBIR_MODELO_CONTRATO", "contrato_modelo", m.id, {"nombre": m.nombre, "sha256": m.sha256})
    db.commit()
    return {**_m(m, db), **_analisis(marc)}


@router.post("/contrato-modelos/verificar")
async def verificar(archivo: UploadFile = File(...), u: Usuario = Depends(LEE)):
    """Revisa un .docx sin guardarlo: marcadores reconocidos y desconocidos."""
    marc = _validar_docx(await archivo.read())
    a = _analisis(marc)
    return {**a, "reconocidos": [x for x in marc if x in VARIABLES], "total": len(marc)}


class ModeloPut(BaseModel):
    nombre: str = Field(min_length=3, max_length=150)
    modalidad: str = "TODAS"
    adenda_nro: int = 0
    descripcion: str = ""
    activo: bool = True


@router.put("/contrato-modelos/{mid}")
def editar_modelo(mid: int, d: ModeloPut, u: Usuario = Depends(ESCRIBE), db: Session = Depends(get_db)):
    m = db.get(ContratoModelo, mid)
    if not m or d.modalidad not in ("EVENTUAL", "CONSULTOR_LINEA", "TODAS") or d.adenda_nro not in (0, 1, 2):
        raise HTTPException(404, "Modelo no encontrado o datos inválidos")
    if db.execute(select(ContratoModelo).where(ContratoModelo.nombre == d.nombre, ContratoModelo.id != mid)).scalars().first():
        raise HTTPException(409, "Ya existe otro modelo con ese nombre")
    m.nombre, m.modalidad, m.adenda_nro, m.descripcion, m.activo = d.nombre, d.modalidad, d.adenda_nro if m.tipo == "ADENDA" else 0, d.descripcion, d.activo
    log(db, u, "EDITAR_MODELO_CONTRATO", "contrato_modelo", m.id, d.model_dump())
    db.commit()
    return _m(m, db)


@router.post("/contrato-modelos/{mid}/reemplazar")
async def reemplazar(mid: int, archivo: UploadFile = File(...), u: Usuario = Depends(ESCRIBE), db: Session = Depends(get_db)):
    m = db.get(ContratoModelo, mid)
    if not m:
        raise HTTPException(404, "Modelo no encontrado")
    data = await archivo.read()
    marc = _validar_docx(data)
    m.archivo, m.version, m.sha256, m.es_base, m.nombre_archivo = data, m.version + 1, hashlib.sha256(data).hexdigest(), False, (archivo.filename or m.nombre_archivo)[:200]
    log(db, u, "NUEVA_VERSION_MODELO", "contrato_modelo", m.id, {"version": m.version, "sha256": m.sha256})
    db.commit()
    return {**_m(m, db), **_analisis(marc)}


@router.get("/contrato-modelos/{mid}/descargar")
def descargar_modelo(mid: int, u: Usuario = Depends(LEE), db: Session = Depends(get_db)):
    m = db.get(ContratoModelo, mid)
    if not m:
        raise HTTPException(404, "Modelo no encontrado")
    return Response(m.archivo, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    headers={"Content-Disposition": disposicion(f"{m.nombre.replace(" ", "_")}_v{m.version}.docx", "attachment")})


@router.delete("/contrato-modelos/{mid}")
def borrar_modelo(mid: int, u: Usuario = Depends(ESCRIBE), db: Session = Depends(get_db)):
    m = db.get(ContratoModelo, mid)
    if not m:
        raise HTTPException(404, "Modelo no encontrado")
    if db.scalar(select(func.count(ContratoDoc.id)).where(ContratoDoc.modelo_id == m.id)):
        raise HTTPException(409, "El modelo ya se usó en documentos: desactívelo en vez de eliminarlo")
    log(db, u, "ELIMINAR_MODELO_CONTRATO", "contrato_modelo", m.id, {"nombre": m.nombre})
    db.delete(m)
    db.commit()
    return {"ok": True}


class CfgIn(BaseModel):
    prefijo_principal: str = Field(min_length=1, max_length=20, pattern=r"^[A-Za-z0-9-]+$")
    prefijo_adenda: str = Field(min_length=1, max_length=20, pattern=r"^[A-Za-z0-9-]+$")
    dias_alerta: int = Field(ge=1, le=365)
    bloquear_exceso_gestion: bool = False
    entidad_nit: str = Field(default="", max_length=30)
    rep_nombre: str = Field(default="", max_length=150)
    rep_cargo: str = Field(default="", max_length=200)
    rep_facultad: str = Field(default="", max_length=1500)
    rpa_designacion: str = Field(default="", max_length=1500)


@router.get("/contrato-config")
def get_cfg(u: Usuario = Depends(LEE), db: Session = Depends(get_db)):
    c = svc.get_config(db)
    return {"prefijo_principal": c.prefijo_principal, "prefijo_adenda": c.prefijo_adenda, "dias_alerta": c.dias_alerta, "bloquear_exceso_gestion": c.bloquear_exceso_gestion,
            "entidad_nit": c.entidad_nit, "rep_nombre": c.rep_nombre, "rep_cargo": c.rep_cargo, "rep_facultad": c.rep_facultad, "rpa_designacion": c.rpa_designacion}


@router.put("/contrato-config")
def put_cfg(d: CfgIn, u: Usuario = Depends(ESCRIBE), db: Session = Depends(get_db)):
    c = svc.get_config(db)
    for k, v in d.model_dump().items():
        setattr(c, k, v)
    log(db, u, "EDITAR_CONTRATO_CONFIG", "contrato_config", 1, d.model_dump())
    db.commit()
    return d.model_dump()
