from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import DocPersonal, DocRequisito, Empleado, Usuario
from ..reports import archivo as rep
from ..security import ESCRIBE, LEE
from ..services import archivo as svc
from ..services.proceso import ReglaNegocio
from .deps import disposicion, log

router = APIRouter(prefix="/api/archivo", tags=["archivo"])
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _emp(db, eid) -> Empleado:
    e = db.get(Empleado, eid)
    if not e:
        raise HTTPException(404, "Servidor no encontrado")
    return e


def _req(db, rid) -> DocRequisito:
    r = db.get(DocRequisito, rid)
    if not r:
        raise HTTPException(404, "Requisito no encontrado")
    return r


# ------------------------------------------------------------------ requisitos configurables
class ReqIn(BaseModel):
    nombre: str = Field(min_length=3, max_length=200)
    descripcion: str = Field(default="", max_length=400)
    aplica_item: bool = True
    aplica_eventual: bool = True
    aplica_consultor: bool = True
    obligatorio: bool = True
    requiere_vencimiento: bool = False
    orden: int = Field(default=500, ge=0, le=100000)
    activo: bool = True


def _r(r: DocRequisito, db: Session):
    n = db.scalar(select(func.count(DocPersonal.id)).where(DocPersonal.requisito_id == r.id)) or 0
    return {"id": r.id, "nombre": r.nombre, "descripcion": r.descripcion, "aplica_item": r.aplica_item, "aplica_eventual": r.aplica_eventual, "aplica_consultor": r.aplica_consultor,
            "obligatorio": r.obligatorio, "requiere_vencimiento": r.requiere_vencimiento, "orden": r.orden, "activo": r.activo, "es_base": r.es_base, "clave": r.clave, "registros": n}


@router.get("/requisitos")
def requisitos(u: Usuario = Depends(LEE), db: Session = Depends(get_db)):
    return [_r(r, db) for r in db.execute(select(DocRequisito).order_by(DocRequisito.orden, DocRequisito.id)).scalars().unique()]


@router.post("/requisitos")
def crear_req(d: ReqIn, u: Usuario = Depends(ESCRIBE), db: Session = Depends(get_db)):
    if db.execute(select(DocRequisito).where(DocRequisito.nombre == d.nombre.strip())).scalars().first():
        raise HTTPException(409, "Ya existe un requisito con ese nombre")
    if not (d.aplica_item or d.aplica_eventual or d.aplica_consultor):
        raise HTTPException(422, "Marque al menos una categoría de personal a la que aplica")
    r = DocRequisito(**{**d.model_dump(), "nombre": d.nombre.strip()})
    db.add(r)
    db.flush()
    log(db, u, "CREAR_REQUISITO_ARCHIVO", "doc_requisito", r.id, d.model_dump())
    db.commit()
    return _r(r, db)


@router.put("/requisitos/{rid}")
def editar_req(rid: int, d: ReqIn, u: Usuario = Depends(ESCRIBE), db: Session = Depends(get_db)):
    r = _req(db, rid)
    if db.execute(select(DocRequisito).where(DocRequisito.nombre == d.nombre.strip(), DocRequisito.id != rid)).scalars().first():
        raise HTTPException(409, "Ya existe otro requisito con ese nombre")
    if not (d.aplica_item or d.aplica_eventual or d.aplica_consultor):
        raise HTTPException(422, "Marque al menos una categoría de personal a la que aplica")
    for k, v in d.model_dump().items():
        setattr(r, k, v.strip() if k == "nombre" else v)
    log(db, u, "EDITAR_REQUISITO_ARCHIVO", "doc_requisito", r.id, d.model_dump())
    db.commit()
    return _r(r, db)


@router.delete("/requisitos/{rid}")
def borrar_req(rid: int, u: Usuario = Depends(ESCRIBE), db: Session = Depends(get_db)):
    """Elimina el requisito si nadie ha entregado ese documento; si ya tiene entregas, solo se desactiva (conserva el historial)."""
    r = _req(db, rid)
    if db.scalar(select(func.count(DocPersonal.id)).where(DocPersonal.requisito_id == rid)):
        r.activo = False
        log(db, u, "DESACTIVAR_REQUISITO_ARCHIVO", "doc_requisito", r.id, {"nombre": r.nombre})
        db.commit()
        return {"eliminado": False, "desactivado": True}
    log(db, u, "ELIMINAR_REQUISITO_ARCHIVO", "doc_requisito", r.id, {"nombre": r.nombre})
    db.delete(r)
    db.commit()
    return {"eliminado": True, "desactivado": False}


@router.post("/requisitos/restaurar-base")
def restaurar_base(u: Usuario = Depends(ESCRIBE), db: Session = Depends(get_db)):
    antes = db.scalar(select(func.count(DocRequisito.id)))
    svc.sembrar(db)
    db.flush()
    n = db.scalar(select(func.count(DocRequisito.id))) - antes
    log(db, u, "RESTAURAR_REQUISITOS_BASE", "doc_requisito", "", {"agregados": n})
    db.commit()
    return {"agregados": n}


# ------------------------------------------------------------------ personal y fichas
@router.get("/personal")
def personal(q: str = "", categoria: str = "", estado: str = "", u: Usuario = Depends(LEE), db: Session = Depends(get_db)):
    return svc.listado(db, q, categoria, estado)


@router.get("/personal/{eid}")
def ficha(eid: int, u: Usuario = Depends(LEE), db: Session = Depends(get_db)):
    e = _emp(db, eid)
    return {"empleado": {"id": e.id, "nombre": e.nombre_completo, "ci": e.ci_completo, "cargo": e.cargo, "unidad": e.unidad.nombre if e.unidad else "", "codigo": e.codigo,
                         "domicilio": e.domicilio, "telefono": e.telefono, "correo": e.correo}, **svc.ficha(db, e)}


class MarcaIn(BaseModel):
    estado: str
    fecha_entrega: date | None = None
    folio: str = ""
    observacion: str = ""
    vence: date | None = None


@router.put("/personal/{eid}/docs/{rid}")
def marcar(eid: int, rid: int, d: MarcaIn, u: Usuario = Depends(ESCRIBE), db: Session = Depends(get_db)):
    try:
        r = svc.marcar(db, _emp(db, eid), _req(db, rid), {**d.model_dump(exclude_unset=True), **({"fecha_entrega": d.fecha_entrega.isoformat()} if d.fecha_entrega else {}),
                                                         **({"vence": d.vence.isoformat()} if d.vence else {})}, u.username)
    except ReglaNegocio:
        db.rollback()
        raise
    db.commit()
    return r


@router.post("/personal/{eid}/docs/{rid}/archivo")
async def subir(eid: int, rid: int, archivo: UploadFile = File(...), fecha_entrega: str = Form(""), folio: str = Form(""), vence: str = Form(""),
                u: Usuario = Depends(ESCRIBE), db: Session = Depends(get_db)):
    data = await archivo.read(svc.MAX_BYTES + 1)
    try:
        r = svc.subir(db, _emp(db, eid), _req(db, rid), archivo.filename or "documento", data, {"fecha_entrega": fecha_entrega, "folio": folio, "vence": vence}, u.username)
    except ReglaNegocio:
        db.rollback()
        raise
    except ValueError:
        db.rollback()
        raise HTTPException(422, "Fecha inválida (use AAAA-MM-DD)")
    db.commit()
    return r


@router.get("/personal/{eid}/docs/{rid}/archivo")
def ver_archivo(eid: int, rid: int, u: Usuario = Depends(LEE), db: Session = Depends(get_db)):
    d = db.execute(select(DocPersonal).where(DocPersonal.empleado_id == eid, DocPersonal.requisito_id == rid)).scalars().first()
    if not d or not d.archivo:
        raise HTTPException(404, "Sin copia digital")
    return Response(d.archivo, media_type=d.mime, headers={"Content-Disposition": disposicion(f"{d.nombre_archivo}", "inline"), "X-Content-Type-Options": "nosniff",
                                                           "Content-Security-Policy": "default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline'"})


@router.delete("/personal/{eid}/docs/{rid}/archivo")
def quitar(eid: int, rid: int, u: Usuario = Depends(ESCRIBE), db: Session = Depends(get_db)):
    try:
        svc.quitar_archivo(db, _emp(db, eid), _req(db, rid), u.username)
    except ReglaNegocio:
        db.rollback()
        raise
    db.commit()
    return {"ok": True}


# ------------------------------------------------------------------ reportes
@router.get("/personal/{eid}/reporte.pdf")
def reporte_pdf(eid: int, u: Usuario = Depends(LEE), db: Session = Depends(get_db)):
    e = _emp(db, eid)
    return Response(rep.ficha_pdf(db, e), media_type="application/pdf", headers={"Content-Disposition": disposicion(f"Archivo_{e.ci}.pdf", "attachment")})


@router.get("/personal/{eid}/reporte.docx")
def reporte_docx(eid: int, u: Usuario = Depends(LEE), db: Session = Depends(get_db)):
    e = _emp(db, eid)
    return Response(rep.ficha_docx(db, e), media_type=DOCX, headers={"Content-Disposition": disposicion(f"Archivo_{e.ci}.docx", "attachment")})


@router.get("/informe.docx")
def informe(cite: str = "", u: Usuario = Depends(LEE), db: Session = Depends(get_db)):
    return Response(rep.informe_docx(db, cite[:80]), media_type=DOCX, headers={"Content-Disposition": disposicion(f"Informe_Estado_Archivo_Personal_{date.today():%Y-%m-%d}.docx", "attachment")})


@router.get("/matriz.xlsx")
def matriz(u: Usuario = Depends(LEE), db: Session = Depends(get_db)):
    return Response(rep.matriz_xlsx(db), media_type=XLSX, headers={"Content-Disposition": disposicion(f"Matriz_Archivo_Personal_{date.today():%Y-%m-%d}.xlsx", "attachment")})
