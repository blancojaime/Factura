"""Archivo de documentación del personal: requisitos configurables, entrega (digital o física), faltantes y vencimientos.

Categorías: ITEM (personal permanente / con ítem), EVENTUAL y CONSULTOR (consultor individual de línea). La lista base de requisitos es un
EJEMPLO basado en la práctica habitual de la administración pública boliviana: la institución debe ajustarla a su reglamento (agregar, quitar,
reordenar y marcar a qué personal aplica cada documento).
"""
from __future__ import annotations

import hashlib
import re
from datetime import date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import audit
from ..models import ContratoDoc, DocPersonal, DocRequisito, Empleado, Memorandum
from .proceso import ReglaNegocio

MAX_BYTES = 10 * 1024 * 1024
CATEGORIAS = {"ITEM": "Personal permanente / con ítem", "EVENTUAL": "Personal eventual", "CONSULTOR": "Consultor individual de línea"}
POR_VENCER_DIAS = 30

# nombre, descripción, ítem, eventual, consultor, obligatorio, vence, clave
BASE = [
    ("Cédula de identidad (fotocopia vigente)", "Anverso y reverso", 1, 1, 1, 1, 1, ""),
    ("Hoja de vida (currículum vitae) documentada", "Con respaldos de formación y experiencia", 1, 1, 1, 1, 0, ""),
    ("Título académico, diploma o título en provisión nacional", "Según el nivel que exija el cargo", 1, 1, 1, 1, 0, ""),
    ("Certificados de trabajo y de capacitación", "Respaldo de la experiencia declarada", 1, 1, 1, 1, 0, ""),
    ("Certificado de antecedentes penales (REJAP)", "Vigente a la fecha de ingreso", 1, 1, 1, 1, 1, ""),
    ("Declaración Jurada de Bienes y Rentas", "Presentada a la Contraloría y copia al archivo", 1, 1, 1, 1, 0, ""),
    ("Certificado de solvencia fiscal (sin pliego de cargo)", "Emitido por la Contraloría General del Estado", 1, 1, 1, 1, 1, ""),
    ("Declaración jurada de no incompatibilidad", "No percibir otra remuneración incompatible del Estado", 1, 1, 1, 1, 0, ""),
    ("Fotografía 4x4", "Fondo claro", 1, 1, 1, 0, 0, ""),
    ("Libreta de servicio militar (varones)", "Cuando corresponda", 1, 1, 0, 0, 0, ""),
    ("Certificado de afiliación a la Gestora (NUA/CUA)", "Seguro de largo plazo", 1, 1, 1, 0, 0, ""),
    ("NIT activo / certificado de inscripción", "Impuestos Nacionales", 0, 0, 1, 1, 0, ""),
    ("Formulario RC-IVA (Form. 110)", "Dependiente: retención de RC-IVA", 1, 1, 0, 0, 0, ""),
    ("Certificado médico de aptitud", "Opcional según reglamento", 1, 1, 0, 0, 1, ""),
    ("Datos de cuenta bancaria para el pago", "Fotocopia de la cuenta o certificado", 1, 1, 1, 0, 0, ""),
    ("Memorándum de designación", "Documento que designa al cargo (permanentes)", 1, 0, 0, 1, 0, "MEMO_DESIGNACION"),
    ("Acta de posesión / toma de posesión del cargo", "Permanentes y designados", 1, 0, 0, 0, 0, ""),
    ("Contrato suscrito", "Contrato principal firmado por ambas partes", 0, 1, 1, 1, 0, "CONTRATO"),
    ("Adendas suscritas", "Solo si el contrato fue ampliado", 0, 1, 1, 0, 0, "ADENDA"),
]


def sembrar(db: Session) -> None:
    existentes = {r.nombre for r in db.execute(select(DocRequisito)).scalars()}
    for i, (n, d, it, ev, co, ob, ve, cl) in enumerate(BASE, 1):
        if n not in existentes:
            db.add(DocRequisito(nombre=n, descripcion=d, aplica_item=bool(it), aplica_eventual=bool(ev), aplica_consultor=bool(co), obligatorio=bool(ob),
                                requiere_vencimiento=bool(ve), orden=i * 10, es_base=True, clave=cl))


def categoria(emp: Empleado) -> tuple[str, bool]:
    """(categoría, tiene_contrato). Sin contrato registrado se asume ITEM y se advierte."""
    if not emp.contratos:
        return "ITEM", False
    c = max(emp.contratos, key=lambda x: x.fecha_inicio)
    return {"PERMANENTE": "ITEM", "EVENTUAL": "EVENTUAL", "CONSULTOR_LINEA": "CONSULTOR"}[c.modalidad], True


def _aplica(r: DocRequisito, cat: str) -> bool:
    return {"ITEM": r.aplica_item, "EVENTUAL": r.aplica_eventual, "CONSULTOR": r.aplica_consultor}[cat]


def requisitos_de(db: Session, cat: str) -> list[DocRequisito]:
    rs = db.execute(select(DocRequisito).where(DocRequisito.activo == True).order_by(DocRequisito.orden, DocRequisito.id)).scalars().unique().all()  # noqa: E712
    return [r for r in rs if _aplica(r, cat)]


def _sistema(db: Session, emp: Empleado) -> dict[str, list[str]]:
    """Documentos que el propio sistema ya elaboró para el servidor (vinculan con CONTRATO / ADENDA / MEMO_DESIGNACION)."""
    out = {"CONTRATO": [], "ADENDA": [], "MEMO_DESIGNACION": []}
    for c in db.execute(select(ContratoDoc).where(ContratoDoc.empleado_id == emp.id, ContratoDoc.estado == "EMITIDO")).scalars().unique():
        out["CONTRATO" if c.tipo == "PRINCIPAL" else "ADENDA"].append(c.codigo)
    for m in db.execute(select(Memorandum).where(Memorandum.empleado_id == emp.id, Memorandum.tipo == "DESIGNACION", Memorandum.estado == "EMITIDO")).scalars().unique():
        out["MEMO_DESIGNACION"].append(m.cite)
    return out


def ficha(db: Session, emp: Empleado, hoy: date | None = None) -> dict:
    """Estado documental de un servidor: cada requisito aplicable con su estado y los totales."""
    hoy = hoy or date.today()
    cat, con_contrato = categoria(emp)
    docs = {d.requisito_id: d for d in db.execute(select(DocPersonal).where(DocPersonal.empleado_id == emp.id)).scalars().unique()}
    sis = _sistema(db, emp)
    filas, resumen = [], {"total": 0, "entregados": 0, "faltantes": 0, "vencidos": 0, "por_vencer": 0, "no_aplica": 0, "opc_faltantes": 0, "opc_entregados": 0}
    for r in requisitos_de(db, cat):
        d = docs.get(r.id)
        if d is None:
            estado = "FALTANTE"
        elif d.estado == "NO_APLICA":
            estado = "NO_APLICA"
        elif r.requiere_vencimiento and d.vence and d.vence < hoy:
            estado = "VENCIDO"
        elif r.requiere_vencimiento and d.vence and (d.vence - hoy).days <= POR_VENCER_DIAS:
            estado = "POR_VENCER"
        else:
            estado = "ENTREGADO"
        if r.obligatorio and estado != "NO_APLICA":
            resumen["total"] += 1
            if estado in ("ENTREGADO", "POR_VENCER"):
                resumen["entregados"] += 1
            elif estado == "FALTANTE":
                resumen["faltantes"] += 1
            else:
                resumen["vencidos"] += 1
        elif estado in ("FALTANTE", "VENCIDO"):
            resumen["opc_faltantes"] += 1
        elif estado in ("ENTREGADO", "POR_VENCER"):
            resumen["opc_entregados"] += 1
        if estado == "POR_VENCER":
            resumen["por_vencer"] += 1
        if estado == "NO_APLICA":
            resumen["no_aplica"] += 1
        filas.append({"requisito_id": r.id, "nombre": r.nombre, "descripcion": r.descripcion, "obligatorio": r.obligatorio, "requiere_vencimiento": r.requiere_vencimiento,
                      "clave": r.clave, "estado": estado, "fecha_entrega": d.fecha_entrega.isoformat() if d and d.fecha_entrega else None, "folio": d.folio if d else "",
                      "observacion": d.observacion if d else "", "vence": d.vence.isoformat() if d and d.vence else None,
                      "tiene_archivo": bool(d and d.archivo), "nombre_archivo": d.nombre_archivo if d else "", "tamano": d.tamano if d else 0,
                      "en_sistema": sis.get(r.clave, []) if r.clave else []})
    resumen["porcentaje"] = round(100 * resumen["entregados"] / resumen["total"], 1) if resumen["total"] else 100.0
    resumen["completo"] = resumen["faltantes"] == 0 and resumen["vencidos"] == 0
    return {"empleado_id": emp.id, "categoria": cat, "categoria_nombre": CATEGORIAS[cat], "con_contrato": con_contrato, "resumen": resumen, "documentos": filas}


def listado(db: Session, q: str = "", categoria_f: str = "", estado: str = "") -> list[dict]:
    out = []
    for e in db.execute(select(Empleado).order_by(Empleado.apellidos, Empleado.nombres)).scalars().unique():
        if q and q.lower() not in f"{e.nombres} {e.apellidos} {e.ci} {e.cargo}".lower():
            continue
        f = ficha(db, e)
        if categoria_f and f["categoria"] != categoria_f:
            continue
        r = f["resumen"]
        if estado == "COMPLETO" and not r["completo"]:
            continue
        if estado == "INCOMPLETO" and r["completo"]:
            continue
        out.append({"empleado_id": e.id, "nombre": e.nombre_completo, "ci": e.ci_completo, "cargo": e.cargo, "unidad": e.unidad.nombre if e.unidad else "",
                    "activo": e.activo, "categoria": f["categoria"], "categoria_nombre": f["categoria_nombre"], "con_contrato": f["con_contrato"], **{k: r[k] for k in r}})
    return out


# ----------------------------------------------------------------------------- carga de archivos
def validar_archivo(nombre: str, data: bytes) -> tuple[str, str]:
    """Acepta solo PDF, PNG o JPG (verifica la firma real del archivo, no la extensión) de hasta 10 MB."""
    if not data:
        raise ReglaNegocio("El archivo está vacío")
    if len(data) > MAX_BYTES:
        raise ReglaNegocio(f"El archivo supera el máximo de {MAX_BYTES // (1024 * 1024)} MB")
    if data.startswith(b"%PDF-"):
        mime = "application/pdf"
    elif data.startswith(b"\x89PNG\r\n\x1a\n"):
        mime = "image/png"
    elif data.startswith(b"\xff\xd8\xff"):
        mime = "image/jpeg"
    else:
        raise ReglaNegocio("Formato no permitido: solo PDF o imagen (PNG/JPG)")
    base = re.sub(r"[^A-Za-z0-9._ -]", "_", (nombre or "documento").replace("\\", "/").split("/")[-1])[:120] or "documento"
    ext = {"application/pdf": ".pdf", "image/png": ".png", "image/jpeg": ".jpg"}[mime]
    if not base.lower().endswith((ext, ".jpeg") if ext == ".jpg" else (ext,)):
        base += ext
    return mime, base


def _fila(db: Session, emp: Empleado, req: DocRequisito, usuario: str) -> DocPersonal:
    d = db.execute(select(DocPersonal).where(DocPersonal.empleado_id == emp.id, DocPersonal.requisito_id == req.id)).scalars().first()
    if d is None:
        d = DocPersonal(empleado_id=emp.id, requisito_id=req.id, estado="ENTREGADO")
        db.add(d)
    d.actualizado_por, d.actualizado = usuario, datetime.now()
    return d


def marcar(db: Session, emp: Empleado, req: DocRequisito, datos: dict, usuario: str) -> dict:
    """Registra entrega física, 'no aplica' o vuelve a FALTANTE (estado=FALTANTE borra el registro)."""
    estado = datos.get("estado")
    if estado not in ("ENTREGADO", "NO_APLICA", "FALTANTE"):
        raise ReglaNegocio("Estado inválido (ENTREGADO, NO_APLICA o FALTANTE)")
    if estado == "FALTANTE":
        d = db.execute(select(DocPersonal).where(DocPersonal.empleado_id == emp.id, DocPersonal.requisito_id == req.id)).scalars().first()
        if d:
            db.delete(d)
        audit.registrar(db, usuario, "ARCHIVO_FALTANTE", "doc_personal", f"{emp.id}/{req.id}", {"servidor": emp.ci, "documento": req.nombre})
        return {"ok": True}
    d = _fila(db, emp, req, usuario)
    d.estado = estado
    ent = datos.get("fecha_entrega")
    d.fecha_entrega = date.fromisoformat(ent) if ent else (d.fecha_entrega or date.today())
    if d.fecha_entrega > date.today() + timedelta(days=1):
        raise ReglaNegocio("La fecha de entrega no puede ser futura")
    d.folio, d.observacion = str(datos.get("folio", d.folio) or "")[:40], str(datos.get("observacion", d.observacion) or "")[:300]
    v = datos.get("vence")
    d.vence = date.fromisoformat(v) if v else (None if "vence" in datos else d.vence)
    if estado == "NO_APLICA" and len(d.observacion.strip()) < 3:
        raise ReglaNegocio("Indique el motivo por el que el documento no aplica")
    audit.registrar(db, usuario, "ARCHIVO_MARCAR", "doc_personal", f"{emp.id}/{req.id}", {"servidor": emp.ci, "documento": req.nombre, "estado": estado})
    return {"ok": True}


def subir(db: Session, emp: Empleado, req: DocRequisito, nombre: str, data: bytes, datos: dict, usuario: str) -> dict:
    mime, base = validar_archivo(nombre, data)
    d = _fila(db, emp, req, usuario)
    d.estado, d.archivo, d.nombre_archivo, d.mime, d.tamano = "ENTREGADO", data, base, mime, len(data)
    d.sha256 = hashlib.sha256(data).hexdigest()
    d.fecha_entrega = date.fromisoformat(datos["fecha_entrega"]) if datos.get("fecha_entrega") else (d.fecha_entrega or date.today())
    if datos.get("vence"):
        d.vence = date.fromisoformat(datos["vence"])
    if datos.get("folio"):
        d.folio = str(datos["folio"])[:40]
    audit.registrar(db, usuario, "ARCHIVO_SUBIR", "doc_personal", f"{emp.id}/{req.id}", {"servidor": emp.ci, "documento": req.nombre, "archivo": base, "sha256": d.sha256, "bytes": len(data)})
    return {"ok": True, "archivo": base, "sha256": d.sha256}


def quitar_archivo(db: Session, emp: Empleado, req: DocRequisito, usuario: str) -> None:
    d = db.execute(select(DocPersonal).where(DocPersonal.empleado_id == emp.id, DocPersonal.requisito_id == req.id)).scalars().first()
    if not d or not d.archivo:
        raise ReglaNegocio("No hay archivo cargado")
    d.archivo, d.nombre_archivo, d.mime, d.tamano, d.sha256 = None, "", "", 0, ""
    audit.registrar(db, usuario, "ARCHIVO_QUITAR_COPIA", "doc_personal", f"{emp.id}/{req.id}", {"servidor": emp.ci, "documento": req.nombre})


def estadisticas(db: Session) -> dict:
    """Datos del informe institucional: por categoría y por documento."""
    pers = listado(db)
    por_cat: dict = {}
    for p in pers:
        c = por_cat.setdefault(p["categoria"], {"nombre": p["categoria_nombre"], "personas": 0, "completos": 0, "total": 0, "entregados": 0, "faltantes": 0, "vencidos": 0})
        c["personas"] += 1
        c["completos"] += 1 if p["completo"] else 0
        for k in ("total", "entregados", "faltantes", "vencidos"):
            c[k] += p[k]
    por_doc: dict[str, dict] = {}
    for p in pers:
        e = db.get(Empleado, p["empleado_id"])
        for f in ficha(db, e)["documentos"]:
            if not f["obligatorio"] or f["estado"] == "NO_APLICA":
                continue
            d = por_doc.setdefault(f["nombre"], {"nombre": f["nombre"], "aplica": 0, "entregados": 0, "faltantes": 0, "vencidos": 0})
            d["aplica"] += 1
            if f["estado"] in ("ENTREGADO", "POR_VENCER"):
                d["entregados"] += 1
            elif f["estado"] == "FALTANTE":
                d["faltantes"] += 1
            else:
                d["vencidos"] += 1
    return {"personas": pers, "por_categoria": por_cat, "por_documento": sorted(por_doc.values(), key=lambda x: -(x["faltantes"] + x["vencidos"]))}
