"""Administración de personal a contrato: contratos principales y adendas por tiempo.

* Fecha de fin CALCULADA: inicio + plazo (meses o días). Meses: el último día es la víspera del mismo día N meses después
  (inicio 15/03 + 3 meses -> 14/06); si el inicio es día 1, termina el último día del mes N (01/01 + 12 meses -> 31/12). Días: inicio + N - 1.
* Codificación AUTOMÁTICA al emitir: principal «CT-EV-021/2026» (eventual) o «CT-CIL-007/2026» (consultor en línea), con correlativo
  por serie y gestión (atómico, sin reutilización); adenda «<código del principal>-AD01», «-AD02»… por orden de emisión.
* Al emitir un principal se crea (o actualiza) el contrato de planilla del servidor; una adenda amplía su fecha de fin. Anular lo revierte.
"""
from __future__ import annotations

import calendar
import io
import json
import re
from datetime import date, datetime, timedelta
from decimal import Decimal

import docx
from docx.oxml.ns import qn
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import audit
from ..models import (Contrato, ContratoConfig, ContratoDoc, ContratoModelo, Empleado, Entidad, Liquidacion, UnidadOrganizacional)
from .memos import fecha_larga
from .proceso import ReglaNegocio, exigir_abierto, siguiente_correlativo

MODALIDADES = {"EVENTUAL": "personal eventual", "CONSULTOR_LINEA": "consultor individual de línea"}
SERIE = {"EVENTUAL": "EV", "CONSULTOR_LINEA": "CIL"}
TITULO = {"EVENTUAL": "CONTRATO ADMINISTRATIVO DE PERSONAL EVENTUAL", "CONSULTOR_LINEA": "CONTRATO DE CONSULTORÍA INDIVIDUAL DE LÍNEA"}
BASE_LEGAL = {
    "EVENTUAL": "la Constitución Política del Estado, la Ley N° 1178 (SAFCO), la Ley N° 2027 (Estatuto del Funcionario Público), el D.S. N° 26115 "
                "(Normas Básicas del Sistema de Administración de Personal), el Reglamento Interno de Personal y demás normativa vigente",
    "CONSULTOR_LINEA": "la Constitución Política del Estado, la Ley N° 1178 (SAFCO), el D.S. N° 0181 (Normas Básicas del Sistema de Administración de "
                       "Bienes y Servicios) y demás normativa vigente",
}
# Datos del proceso de contratación que el usuario completa por documento (clave = variable en minúscula en `datos`).
# (etiqueta, ámbito, multilínea, valor por defecto)
CAMPOS = {
    "NIT": ("NIT del consultor", "PRINCIPAL", False, ""),
    "CODIGO_PROCESO": ("Código del proceso (ej. UCEP/MENOR/CIL/018/2025)", "PRINCIPAL", False, ""),
    "MODALIDAD_CONTRATACION": ("Modalidad de contratación (menor, ANPE…)", "PRINCIPAL", False, "menor"),
    "CITE_INVITACION": ("Cite de la invitación al proceso", "PRINCIPAL", False, ""),
    "INFORME_EVALUACION": ("Informe de evaluación (cite)", "PRINCIPAL", False, ""),
    "FECHA_INFORME_EVALUACION": ("Fecha del informe de evaluación", "PRINCIPAL", False, ""),
    "CERT_PRESUPUESTARIA": ("Certificación presupuestaria (N° y fecha)", "PRINCIPAL", False, ""),
    "CERT_POA": ("Certificación POA (N° y fecha)", "PRINCIPAL", False, ""),
    "AVISO_ADJUDICACION": ("Aviso de adjudicación (N° y fecha)", "PRINCIPAL", False, ""),
    "REPRESENTANTE_FACULTAD": ("Facultad del representante (resolución que lo faculta)", "AMBOS", True, ""),
    "DOCUMENTOS_INTEGRANTES": ("Otros documentos integrantes del contrato (uno por línea)", "PRINCIPAL", True,
                               "Certificado de Antecedentes Penales (REJAP).\nCertificado de No Violencia (CENVI).\nFotocopia de la Cédula de Identidad.\n"
                               "Fotocopia del Número de Identificación Tributaria (NIT).\nCertificación electrónica del NIT, estado activo y habilitado."),
    "LUGAR_PRESTACION": ("Lugar de prestación del servicio", "PRINCIPAL", False, ""),
    "SUPERVISOR": ("Supervisor / inmediato superior", "PRINCIPAL", False, ""),
    "FUNCIONES": ("Funciones principales", "PRINCIPAL", True, ""),
    # --- contratos modificatorios (adendas)
    "INFORME_TECNICO": ("Informe técnico que solicita la modificación (cite)", "ADENDA", False, ""),
    "FECHA_INFORME_TECNICO": ("Fecha del informe técnico", "ADENDA", False, ""),
    "UNIDAD_SOLICITANTE": ("Unidad que emite el informe técnico", "ADENDA", False, "Coordinación Técnica"),
    "EVALUACION_DESEMPENO": ("Evaluación de desempeño (elaborada por …)", "ADENDA", False, ""),
    "RESPALDO_PRESUPUESTARIO_TIPO": ("Tipo de respaldo presupuestario", "ADENDA", False, "Certificación Presupuestaria"),
    "RESPALDO_PRESUPUESTARIO": ("Respaldo presupuestario (N°)", "ADENDA", False, ""),
    "FECHA_RESPALDO_PRESUPUESTARIO": ("Fecha del respaldo presupuestario", "ADENDA", False, ""),
    "CERT_POA_ADENDA": ("Certificación POA de la modificación (N°)", "ADENDA", False, ""),
    "FECHA_CERT_POA_ADENDA": ("Fecha de la certificación POA", "ADENDA", False, ""),
    "INFORME_LEGAL": ("Informe legal (cite)", "ADENDA", False, ""),
    "FECHA_INFORME_LEGAL": ("Fecha del informe legal", "ADENDA", False, ""),
}
MAX_MODIFICACIONES_CIL = 2      # cláusula «Modificaciones al contrato» y Art. 89 del D.S. 0181: hasta 2 modificaciones


def dias_comerciales(inicio: date, fin: date) -> int:
    """Días comerciales (mes de 30 días) entre dos fechas, ambas inclusivas. Sirve para el monto total proporcional."""
    def u(d):
        return 30 if d.day == 31 or (d.month == 2 and d.day == calendar.monthrange(d.year, 2)[1]) else d.day
    return (fin.year - inicio.year) * 360 + (fin.month - inicio.month) * 30 + (u(fin) - u(inicio)) + 1


ORDINALES = ["", "primera", "segunda", "tercera", "cuarta", "quinta", "sexta", "séptima", "octava", "novena", "décima"]


# ----------------------------------------------------------------------------- número en letras (Bs)
_U = ["", "UNO", "DOS", "TRES", "CUATRO", "CINCO", "SEIS", "SIETE", "OCHO", "NUEVE", "DIEZ", "ONCE", "DOCE", "TRECE", "CATORCE", "QUINCE",
      "DIECISÉIS", "DIECISIETE", "DIECIOCHO", "DIECINUEVE", "VEINTE", "VEINTIUNO", "VEINTIDÓS", "VEINTITRÉS", "VEINTICUATRO", "VEINTICINCO",
      "VEINTISÉIS", "VEINTISIETE", "VEINTIOCHO", "VEINTINUEVE"]
_D = {3: "TREINTA", 4: "CUARENTA", 5: "CINCUENTA", 6: "SESENTA", 7: "SETENTA", 8: "OCHENTA", 9: "NOVENTA"}
_C = ["", "CIENTO", "DOSCIENTOS", "TRESCIENTOS", "CUATROCIENTOS", "QUINIENTOS", "SEISCIENTOS", "SETECIENTOS", "OCHOCIENTOS", "NOVECIENTOS"]


def _cientos(n: int) -> str:
    if n == 0:
        return ""
    if n == 100:
        return "CIEN"
    c, r = divmod(n, 100)
    partes = [_C[c]] if c else []
    if r < 30:
        if r:
            partes.append(_U[r])
    else:
        d, u = divmod(r, 10)
        partes.append(_D[d] + (f" Y {_U[u]}" if u else ""))
    return " ".join(partes)


def _apocope(s: str) -> str:
    if s.endswith("VEINTIUNO"):
        return s[:-9] + "VEINTIÚN"
    return s[:-1] if s.endswith("UNO") else s


def entero_en_letras(n: int) -> str:
    if n == 0:
        return "CERO"
    if n >= 10 ** 9:
        raise ValueError("número demasiado grande")
    mill, resto = divmod(n, 10 ** 6)
    miles, unidades = divmod(resto, 1000)
    out = []
    if mill:
        out.append("UN MILLÓN" if mill == 1 else _apocope(_cientos(mill)) + " MILLONES")
    if miles:
        out.append("MIL" if miles == 1 else _apocope(_cientos(miles)) + " MIL")
    if unidades:
        out.append(_cientos(unidades))
    return " ".join(out)


def monto_literal(x: Decimal | float | str) -> str:
    """6350 -> 'SEIS MIL TRESCIENTOS CINCUENTA 00/100 BOLIVIANOS'."""
    d = Decimal(str(x)).quantize(Decimal("0.01"))
    ent, cent = int(d), int((d - int(d)) * 100)
    return f"{_apocope(entero_en_letras(ent))} {cent:02d}/100 BOLIVIANOS"      # «…Y UN 00/100 BOLIVIANOS»


def bs(x) -> str:
    return f"{Decimal(str(x)):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def plazo_texto(valor: int, unidad: str) -> str:
    n = entero_en_letras(valor).lower()
    n = {"uno": "un", "veintiuno": "veintiún"}.get(n, re.sub(r"uno$", "un", n))
    if unidad == "MESES":
        return f"{n} ({valor}) {'mes' if valor == 1 else 'meses'}"
    return f"{n} ({valor}) {'día' if valor == 1 else 'días'}"


# ----------------------------------------------------------------------------- fechas
def _sumar_meses(d: date, n: int) -> date:
    m = d.month - 1 + n
    y, mes = d.year + m // 12, m % 12 + 1
    return date(y, mes, min(d.day, calendar.monthrange(y, mes)[1]))


def calcular_fin(inicio: date, valor: int, unidad: str) -> date:
    """Fecha de FIN del contrato a partir del inicio y del plazo."""
    if valor < 1:
        raise ReglaNegocio("El plazo debe ser de al menos 1")
    if unidad == "DIAS":
        return inicio + timedelta(days=valor - 1)
    if unidad != "MESES":
        raise ReglaNegocio("La unidad del plazo debe ser MESES o DIAS")
    if inicio.day == 1:
        t = _sumar_meses(inicio, valor - 1)
        return date(t.year, t.month, calendar.monthrange(t.year, t.month)[1])
    return _sumar_meses(inicio, valor) - timedelta(days=1)


def plazo_desde_fin(inicio: date, fin: date) -> tuple[int, str]:
    """Inverso: expresa el lapso inicio–fin en meses exactos si es posible; si no, en días."""
    if fin < inicio:
        raise ReglaNegocio("La fecha de fin es anterior al inicio")
    for k in range(1, 121):
        if calcular_fin(inicio, k, "MESES") == fin:
            return k, "MESES"
    return (fin - inicio).days + 1, "DIAS"


# ----------------------------------------------------------------------------- configuración y modelos
def get_config(db: Session) -> ContratoConfig:
    c = db.get(ContratoConfig, 1)
    if not c:
        c = ContratoConfig(id=1)
        db.add(c)
        db.flush()
    return c


def sembrar(db: Session) -> None:
    """Configuración y modelos base. Los modelos base se mantienen al día por nombre (versión nueva del texto = se actualiza su archivo);
    los base de versiones anteriores que ya no existen se desactivan (no se borran: pueden tener documentos emitidos)."""
    import hashlib
    get_config(db)
    from .modelos_base import MODELOS_BASE, RETIRADOS
    for nombre, tipo, mod, adnro, desc, builder in MODELOS_BASE:
        data = builder()
        sha = hashlib.sha256(data).hexdigest()
        m = db.execute(select(ContratoModelo).where(ContratoModelo.nombre == nombre)).scalars().first()
        if not m:
            db.add(ContratoModelo(nombre=nombre, tipo=tipo, modalidad=mod, adenda_nro=adnro, descripcion=desc, archivo=data,
                                  nombre_archivo=nombre.replace(" ", "_") + ".docx", es_base=True, sha256=sha))
        elif m.es_base and (m.sha256 != sha or (m.modalidad, m.adenda_nro) != (mod, adnro)):
            m.archivo, m.sha256, m.descripcion, m.modalidad, m.adenda_nro = data, sha, desc, mod, adnro
    for nombre in RETIRADOS:
        m = db.execute(select(ContratoModelo).where(ContratoModelo.nombre == nombre, ContratoModelo.es_base == True)).scalars().first()  # noqa: E712
        if m and m.activo:
            m.activo = False
    db.flush()


def elegir_modelo(db: Session, tipo: str, modalidad: str, nro_adenda: int | None, modelo_id: int | None) -> ContratoModelo:
    if modelo_id:
        m = db.get(ContratoModelo, modelo_id)
        if not m or not m.activo or m.tipo != tipo:
            raise ReglaNegocio("El modelo seleccionado no existe, está inactivo o no corresponde al tipo de documento")
        return m
    cands = [m for m in db.execute(select(ContratoModelo).where(ContratoModelo.tipo == tipo, ContratoModelo.activo == True)  # noqa: E712
                                    .order_by(ContratoModelo.id)).scalars()
             if m.modalidad in (modalidad, "TODAS")]
    if not cands:
        raise ReglaNegocio("No hay un modelo activo para este tipo de documento: cargue uno en «Modelos»")

    def puntaje(m):
        pm = 2 if m.modalidad == modalidad else 0
        pa = 0
        if tipo == "ADENDA":
            pa = 3 if (m.adenda_nro == 1 and nro_adenda == 1) or (m.adenda_nro == 2 and (nro_adenda or 0) >= 2) else (1 if m.adenda_nro == 0 else -5)
        return (pm + pa, m.es_base is False)
    return max(cands, key=puntaje)


# ----------------------------------------------------------------------------- datos y validaciones
def _clean(s) -> str:
    return " ".join(str(s or "").split())


def _clean_ml(s) -> str:
    return "\n".join(l for l in (" ".join(x.split()) for x in str(s or "").splitlines()) if l)


def _empleado_nuevo(db: Session, d: dict, usuario: str) -> Empleado:
    ci = _clean(d.get("ci"))
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", ci or "-"):
        raise ReglaNegocio("C.I. inválido (solo letras, números, punto y guion)")
    nombres, apellidos = _clean(d.get("nombres")), _clean(d.get("apellidos"))
    if not nombres or not apellidos:
        raise ReglaNegocio("Nombres y apellidos son obligatorios")
    comp = _clean(d.get("complemento"))
    if db.execute(select(Empleado).where(Empleado.ci == ci, Empleado.complemento == comp)).scalars().first():
        raise ReglaNegocio(f"Ya existe un servidor con C.I. {ci}: selecciónelo de la lista")
    codigo = _clean(d.get("codigo")) or ci
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", codigo) or db.execute(select(Empleado).where(Empleado.codigo == codigo)).scalars().first():
        raise ReglaNegocio(f"El código de reloj «{codigo}» es inválido o ya está en uso")
    e = Empleado(codigo=codigo, ci=ci, complemento=comp, expedido=_clean(d.get("expedido"))[:4], nombres=nombres, apellidos=apellidos,
                 cargo=_clean(d.get("cargo")), domicilio=_clean(d.get("domicilio")), profesion=_clean(d.get("profesion")),
                 telefono=_clean(d.get("telefono")), correo=_clean(d.get("correo")), nacionalidad=_clean(d.get("nacionalidad")) or "Boliviana",
                 estado_civil=_clean(d.get("estado_civil")), activo=True)
    db.add(e)
    db.flush()
    audit.registrar(db, usuario, "CREAR_EMPLEADO", "empleado", e.id, {"ci": ci, "origen": "módulo de contratos"})
    return e


def _cadena(db: Session, principal: ContratoDoc) -> list[ContratoDoc]:
    return db.execute(select(ContratoDoc).where(ContratoDoc.principal_id == principal.id, ContratoDoc.estado == "EMITIDO")
                      .order_by(ContratoDoc.nro_adenda)).scalars().unique().all()


def fin_vigente(db: Session, principal: ContratoDoc) -> date:
    ad = _cadena(db, principal)
    return max([principal.fecha_fin] + [a.fecha_fin for a in ad])


def advertencias(db: Session, c: ContratoDoc) -> list[str]:
    out = []
    if c.fecha_fin.year != c.fecha_inicio.year:
        out.append(f"El plazo termina en {c.fecha_fin.year}, fuera de la gestión fiscal {c.fecha_inicio.year} (no pasa del 31/12). "
                   "Verifique que lo permita su normativa y la disponibilidad presupuestaria.")
    if c.tipo == "ADENDA" and c.principal_id:
        p = db.get(ContratoDoc, c.principal_id)
        prev = max([p.fecha_fin] + [a.fecha_fin for a in _cadena(db, p) if a.id != c.id and (a.nro_adenda or 0) < (c.nro_adenda or 10 ** 6)])
        if c.fecha_inicio != prev + timedelta(days=1):
            out.append(f"La adenda no es consecutiva: el contrato vigente termina el {prev:%d/%m/%Y} y esta adenda inicia el {c.fecha_inicio:%d/%m/%Y}.")
    if c.tipo == "ADENDA" and c.principal_id:
        p0 = db.get(ContratoDoc, c.principal_id)
        if (c.fecha_fin - c.fecha_inicio).days > (p0.fecha_fin - p0.fecha_inicio).days:
            out.append("El plazo de esta modificación excede el plazo del contrato original (Art. 89 del D.S. 0181: cada modificación no debe exceder el plazo establecido en el contrato).")
    sol = db.execute(select(ContratoDoc).where(ContratoDoc.empleado_id == c.empleado_id, ContratoDoc.tipo == "PRINCIPAL", ContratoDoc.estado == "EMITIDO",
                                               ContratoDoc.id != (c.principal_id or c.id), ContratoDoc.fecha_inicio <= c.fecha_fin,
                                               ContratoDoc.fecha_fin >= c.fecha_inicio)).scalars().unique().all()
    for o in sol:
        out.append(f"El servidor ya tiene el contrato {o.codigo} vigente entre {o.fecha_inicio:%d/%m/%Y} y {o.fecha_fin:%d/%m/%Y} (fechas superpuestas).")
    return out


def _normalizar(db: Session, d: dict, usuario: str, c: ContratoDoc | None = None) -> dict:
    tipo = c.tipo if c else d.get("tipo", "PRINCIPAL")
    if tipo not in ("PRINCIPAL", "ADENDA"):
        raise ReglaNegocio("Tipo de documento inválido")
    r: dict = {"tipo": tipo}
    principal = None
    if tipo == "ADENDA":
        pid = c.principal_id if c else d.get("principal_id")
        principal = db.get(ContratoDoc, pid) if pid else None
        if not principal or principal.tipo != "PRINCIPAL" or principal.estado != "EMITIDO":
            raise ReglaNegocio("La adenda debe referirse a un contrato principal EMITIDO")
        previas = db.scalar(select(func.count(ContratoDoc.id)).where(ContratoDoc.principal_id == principal.id, ContratoDoc.estado != "ANULADO",
                                                                      ContratoDoc.id != (c.id if c else 0))) or 0
        if principal.modalidad == "CONSULTOR_LINEA" and previas >= MAX_MODIFICACIONES_CIL:
            raise ReglaNegocio(f"Un contrato de consultoría individual de línea solo admite {MAX_MODIFICACIONES_CIL} modificaciones (cláusula «Modificaciones al contrato» "
                               "y Art. 89 del D.S. 0181). Si una adenda fue emitida por error, anúlela.")
        r["principal_id"] = principal.id
        r["empleado_id"] = principal.empleado_id
        r["modalidad"], r["cargo"], r["unidad"], r["partida"], r["monto"] = principal.modalidad, principal.cargo, principal.unidad, principal.partida, principal.monto
        prev = fin_vigente(db, principal)
        r["fecha_fin_anterior"] = prev
        inicio = date.fromisoformat(str(d["fecha_inicio"])) if d.get("fecha_inicio") else prev + timedelta(days=1)
    else:
        if c and c.empleado_id and not d.get("empleado_id") and not d.get("empleado_nuevo"):
            r["empleado_id"] = c.empleado_id
        elif d.get("empleado_id"):
            if not db.get(Empleado, int(d["empleado_id"])):
                raise ReglaNegocio("Servidor no encontrado")
            r["empleado_id"] = int(d["empleado_id"])
        elif d.get("empleado_nuevo"):
            r["empleado_id"] = _empleado_nuevo(db, d["empleado_nuevo"], usuario).id
        else:
            raise ReglaNegocio("Seleccione al servidor o registre sus datos básicos")
        mod = d.get("modalidad") or (c.modalidad if c else None)
        if mod not in MODALIDADES:
            raise ReglaNegocio("Modalidad: EVENTUAL o CONSULTOR_LINEA (el personal permanente se designa por memorándum)")
        r["modalidad"] = mod
        r["cargo"] = _clean(d.get("cargo") if "cargo" in d else (c.cargo if c else ""))
        if len(r["cargo"]) < 3:
            raise ReglaNegocio("Indique el cargo o servicio contratado")
        r["unidad"] = _clean(d.get("unidad", c.unidad if c else ""))
        r["partida"] = _clean(d.get("partida", c.partida if c else "")) or ("25200" if mod == "CONSULTOR_LINEA" else "12100")
        try:
            monto = Decimal(str(d.get("monto", c.monto if c else "0")))
        except Exception:
            raise ReglaNegocio("Monto inválido")
        if monto <= 0 or monto > 1_000_000:
            raise ReglaNegocio("El haber/honorario mensual debe ser mayor a 0")
        r["monto"] = monto
        if not d.get("fecha_inicio") and not c:
            raise ReglaNegocio("Indique la fecha de inicio")
        inicio = date.fromisoformat(str(d.get("fecha_inicio") or c.fecha_inicio))
    r["fecha_inicio"] = inicio
    # plazo: por valor+unidad O por fecha de fin (se convierte)
    if d.get("fecha_fin") and not d.get("plazo_valor"):
        v, u = plazo_desde_fin(inicio, date.fromisoformat(str(d["fecha_fin"])))
    else:
        v = int(d.get("plazo_valor") or (c.plazo_valor if c else 0))
        u = d.get("plazo_unidad") or (c.plazo_unidad if c else "MESES")
    r["plazo_valor"], r["plazo_unidad"] = v, u
    r["fecha_fin"] = calcular_fin(inicio, v, u)
    r["fecha_suscripcion"] = date.fromisoformat(str(d["fecha_suscripcion"])) if d.get("fecha_suscripcion") else (c.fecha_suscripcion if c else date.today())
    r["objeto"] = str(d.get("objeto", c.objeto if c else "") or "").strip()
    extra = json.loads(c.datos) if c else {}
    for k, v in (d.get("datos") or {}).items():
        K = str(k).upper()
        if K in CAMPOS and isinstance(v, (str, int, float)):
            extra[K.lower()] = _clean_ml(v) if CAMPOS[K][2] else _clean(v)
    r["datos"] = json.dumps(extra, ensure_ascii=False)
    nro = None
    if principal is not None:
        nro = (c.nro_adenda if c and c.nro_adenda else None) or ((db.scalar(select(func.max(ContratoDoc.nro_adenda)).where(
            ContratoDoc.principal_id == principal.id, ContratoDoc.estado != "BORRADOR")) or 0) + 1)
    m = elegir_modelo(db, tipo, r["modalidad"], nro, int(d["modelo_id"]) if d.get("modelo_id") else None)
    r["modelo_id"], r["modelo_nombre"], r["modelo_version"] = m.id, m.nombre, m.version
    return r


def crear_borrador(db: Session, d: dict, usuario: str) -> ContratoDoc:
    campos = _normalizar(db, d, usuario)
    c = ContratoDoc(estado="BORRADOR", creado_por=usuario, **campos)
    if c.tipo == "PRINCIPAL" and c.modalidad:
        c.serie = f"CT-{SERIE[c.modalidad]}"
    db.add(c)
    db.flush()
    c.advertencias = json.dumps(advertencias(db, c), ensure_ascii=False)
    audit.registrar(db, usuario, "CREAR_CONTRATO_DOC", "contrato_doc", c.id, {"tipo": c.tipo, "empleado_id": c.empleado_id, "inicio": str(c.fecha_inicio), "fin": str(c.fecha_fin)})
    return c


def editar_borrador(db: Session, c: ContratoDoc, d: dict, usuario: str) -> ContratoDoc:
    if c.estado != "BORRADOR":
        raise ReglaNegocio("Un documento EMITIDO no se edita; anúlelo y elabore uno nuevo")
    for k, v in _normalizar(db, d, usuario, c).items():
        setattr(c, k, v)
    c.advertencias = json.dumps(advertencias(db, c), ensure_ascii=False)
    audit.registrar(db, usuario, "EDITAR_CONTRATO_DOC", "contrato_doc", c.id, {"fin": str(c.fecha_fin)})
    return c


def _unidad(db: Session, nombre: str):
    if not nombre:
        return None
    u = db.execute(select(UnidadOrganizacional).where(UnidadOrganizacional.nombre == nombre)).scalars().first()
    if not u:
        u = UnidadOrganizacional(nombre=nombre)
        db.add(u)
        db.flush()
    return u


def proximo_codigo(db: Session, c: ContratoDoc) -> str:
    """Código que se asignará al emitir (vista previa, no consume número)."""
    cfg = get_config(db)
    if c.tipo == "ADENDA":
        p = db.get(ContratoDoc, c.principal_id)
        k = (db.scalar(select(func.max(ContratoDoc.nro_adenda)).where(ContratoDoc.principal_id == p.id, ContratoDoc.estado != "BORRADOR")) or 0) + 1
        return f"{p.codigo}-{cfg.prefijo_adenda}{k:02d}"
    from ..models import Correlativo
    g = c.fecha_suscripcion.year
    ult = db.scalar(select(Correlativo.ultimo).where(Correlativo.tipo == f"CONTRATO_{SERIE[c.modalidad]}", Correlativo.gestion == g)) or 0
    return f"{cfg.prefijo_principal}-{SERIE[c.modalidad]}-{ult + 1:03d}/{g}"


def emitir(db: Session, c: ContratoDoc, usuario: str) -> ContratoDoc:
    if c.estado != "BORRADOR":
        raise ReglaNegocio("Solo se emite un documento en BORRADOR")
    cfg = get_config(db)
    c.advertencias = json.dumps(advertencias(db, c), ensure_ascii=False)
    if cfg.bloquear_exceso_gestion and c.fecha_fin.year != c.fecha_inicio.year:
        raise ReglaNegocio("El plazo excede la gestión fiscal y la configuración no lo permite")
    if not c.objeto.strip():
        raise ReglaNegocio("Redacte el objeto del contrato antes de emitir")
    m = db.get(ContratoModelo, c.modelo_id) if c.modelo_id else None
    if not m or not m.activo:
        raise ReglaNegocio("El modelo elegido ya no está disponible: seleccione otro")
    e = c.empleado
    if c.tipo == "PRINCIPAL":
        faltan = [n for n, v in (("domicilio", e.domicilio), ("profesión", e.profesion), ("estado civil", e.estado_civil)) if not (v or "").strip()]
        # los datos personales faltantes salen como [COMPLETAR: …] en el Word: se avisa pero no se bloquea
        if faltan:
            c.advertencias = json.dumps(json.loads(c.advertencias) + [f"Faltan datos del servidor para el contrato: {', '.join(faltan)}."], ensure_ascii=False)
        g = c.fecha_suscripcion.year
        n = siguiente_correlativo(db, f"CONTRATO_{SERIE[c.modalidad]}", g)
        c.gestion, c.correlativo, c.serie = g, n, f"CT-{SERIE[c.modalidad]}"
        c.codigo = f"{cfg.prefijo_principal}-{SERIE[c.modalidad]}-{n:03d}/{g}"
        # ---- contrato de planilla del servidor
        pc = next((x for x in e.contratos if x.fecha_inicio == c.fecha_inicio and x.modalidad == c.modalidad), None)
        if pc is None:
            exigir_abierto(db, c.fecha_inicio)
            pc = Contrato(empleado_id=e.id, modalidad=c.modalidad, fecha_inicio=c.fecha_inicio, haber_basico=c.monto, aplica_aporte=c.modalidad != "CONSULTOR_LINEA")
            db.add(pc)
            datos = json.loads(c.datos or "{}")
            datos["contrato_creado"] = True
            c.datos = json.dumps(datos, ensure_ascii=False)
        pc.haber_basico, pc.partida, pc.fecha_fin, pc.nro_documento = c.monto, c.partida, c.fecha_fin, c.codigo
        db.flush()
        c.contrato_id = pc.id
        e.cargo = c.cargo
        if c.unidad:
            e.unidad = _unidad(db, c.unidad)
        e.activo = True
    else:
        p = db.get(ContratoDoc, c.principal_id)
        if p.estado != "EMITIDO":
            raise ReglaNegocio("El contrato principal ya no está vigente (anulado)")
        prev = fin_vigente(db, p)
        exigir_abierto(db, c.fecha_inicio)
        c.fecha_fin_anterior = prev
        k = (db.scalar(select(func.max(ContratoDoc.nro_adenda)).where(ContratoDoc.principal_id == p.id, ContratoDoc.estado != "BORRADOR")) or 0) + 1
        c.nro_adenda, c.gestion, c.serie, c.correlativo = k, p.gestion, p.serie, p.correlativo
        c.codigo = f"{p.codigo}-{cfg.prefijo_adenda}{k:02d}"
        pc = db.get(Contrato, p.contrato_id) if p.contrato_id else None
        if pc is not None:
            pc.fecha_fin = max(c.fecha_fin, pc.fecha_fin or c.fecha_fin)
            if pc.fecha_baja and pc.fecha_baja <= c.fecha_fin and not pc.causal_baja:
                pc.fecha_baja = None
        c.contrato_id = p.contrato_id
    c.estado, c.emitido_por, c.emitido_en = "EMITIDO", usuario, datetime.now()
    audit.registrar(db, usuario, "EMITIR_CONTRATO_DOC", "contrato_doc", c.id, {"codigo": c.codigo, "tipo": c.tipo, "inicio": str(c.fecha_inicio), "fin": str(c.fecha_fin)})
    return c


def anular(db: Session, c: ContratoDoc, motivo: str, usuario: str) -> ContratoDoc:
    if c.estado != "EMITIDO":
        raise ReglaNegocio("Solo se anula un documento EMITIDO (los borradores se eliminan)")
    if len(motivo.strip()) < 10:
        raise ReglaNegocio("Indique el motivo de la anulación (mínimo 10 caracteres)")
    pc = db.get(Contrato, c.contrato_id) if c.contrato_id else None
    if c.tipo == "PRINCIPAL":
        if _cadena(db, c):
            raise ReglaNegocio("El contrato tiene adendas emitidas: anúlelas primero (de la última a la primera)")
        if pc is not None and json.loads(c.datos or "{}").get("contrato_creado"):
            usado = db.scalar(select(func.count(Liquidacion.id)).where(Liquidacion.contrato_id == pc.id))
            if usado:
                pc.fecha_baja, pc.causal_baja = pc.fecha_inicio, "RESCISION"      # ya tiene planillas: queda como rescindido
            else:
                db.delete(pc)
            c.contrato_id = None
    else:
        ultimas = [a for a in _cadena(db, db.get(ContratoDoc, c.principal_id)) if (a.nro_adenda or 0) > (c.nro_adenda or 0)]
        if ultimas:
            raise ReglaNegocio("Hay adendas posteriores emitidas: anule primero las más recientes")
        if pc is not None:
            pc.fecha_fin = c.fecha_fin_anterior
    c.estado, c.motivo_anulacion = "ANULADO", motivo.strip()
    audit.registrar(db, usuario, "ANULAR_CONTRATO_DOC", "contrato_doc", c.id, {"codigo": c.codigo, "motivo": motivo})
    return c


# ----------------------------------------------------------------------------- variables del modelo y relleno del Word
def variables(db: Session, c: ContratoDoc) -> dict[str, str]:
    ent, e = db.get(Entidad, 1), c.empleado
    p = db.get(ContratoDoc, c.principal_id) if c.principal_id else c
    codigo = c.codigo or proximo_codigo(db, c)
    cod_principal = p.codigo or (proximo_codigo(db, p) if p.id == c.id else "[COMPLETAR: código del contrato principal]")
    total = (c.monto / Decimal(30) * dias_comerciales(c.fecha_inicio, c.fecha_fin)).quantize(Decimal("0.01"))      # mes comercial de 30 días
    cfg = get_config(db)
    datos_p = json.loads(p.datos or "{}")
    datos = json.loads(c.datos or "{}")
    contexto = {**datos_p, **datos}                                     # los datos de la adenda prevalecen sobre los del principal
    pri_fin = p.fecha_fin
    previas, prev_ad = [], []
    if c.tipo == "ADENDA":
        for a in _cadena(db, p):
            if a.id != c.id and (a.nro_adenda or 0) < (c.nro_adenda or 10 ** 6):
                prev_ad.append(a)
                previas.append(f"la Adenda N° {a.nro_adenda} ({a.codigo}) con vigencia hasta el {fecha_larga(a.fecha_fin)}")
    nro = c.nro_adenda or ((db.scalar(select(func.max(ContratoDoc.nro_adenda)).where(ContratoDoc.principal_id == p.id, ContratoDoc.estado != "BORRADOR")) or 0) + 1 if c.tipo == "ADENDA" else 0)
    v = {
        "ENTIDAD": ent.nombre, "ENTIDAD_SIGLA": ent.sigla, "CIUDAD": ent.ciudad, "DIRECCION_ENTIDAD": ent.direccion, "MAE_NOMBRE": ent.mae_nombre, "MAE_CARGO": ent.mae_cargo,
        "RRHH_NOMBRE": ent.rrhh_nombre, "RRHH_CARGO": ent.rrhh_cargo,
        "CODIGO": codigo, "CODIGO_CONTRATO": cod_principal, "TIPO_DOCUMENTO": TITULO[c.modalidad] if c.tipo == "PRINCIPAL" else f"ADENDA N° {nro}",
        "TIPO_CONTRATO_PRINCIPAL": TITULO[c.modalidad], "MODALIDAD_TEXTO": MODALIDADES[c.modalidad], "BASE_LEGAL": BASE_LEGAL[c.modalidad],
        "CONCEPTO_PAGO": "honorario" if c.modalidad == "CONSULTOR_LINEA" else "haber", "NRO_ADENDA": str(nro), "ADENDA_ORDINAL": ORDINALES[nro] if 0 < nro < len(ORDINALES) else str(nro),
        "ADENDAS_ANTERIORES": ("; ".join(previas) if previas else "ninguna"),
        "NOMBRE_COMPLETO": f"{e.nombres} {e.apellidos}".upper(), "NOMBRES": e.nombres, "APELLIDOS": e.apellidos, "CI": e.ci_completo, "EXPEDIDO": e.expedido,
        "NACIONALIDAD": e.nacionalidad, "ESTADO_CIVIL": e.estado_civil, "PROFESION": e.profesion, "DOMICILIO": e.domicilio, "TELEFONO": e.telefono, "CORREO": e.correo,
        "CARGO": c.cargo, "UNIDAD": c.unidad, "PARTIDA": c.partida, "OBJETO": c.objeto, "SUPERVISOR": datos.get("supervisor", ""), "FUNCIONES": datos.get("funciones", ""),
        "MONTO_MENSUAL": bs(c.monto), "MONTO_LITERAL": monto_literal(c.monto), "MONTO_TOTAL": bs(total), "MONTO_TOTAL_LITERAL": monto_literal(total),
        "PLAZO_VALOR": str(c.plazo_valor), "PLAZO_UNIDAD": "meses" if c.plazo_unidad == "MESES" else "días", "PLAZO_TEXTO": plazo_texto(c.plazo_valor, c.plazo_unidad),
        "FECHA_INICIO": fecha_larga(c.fecha_inicio), "FECHA_FIN": fecha_larga(c.fecha_fin), "FECHA_INICIO_CORTA": f"{c.fecha_inicio:%d/%m/%Y}", "FECHA_FIN_CORTA": f"{c.fecha_fin:%d/%m/%Y}",
        "FECHA_SUSCRIPCION": fecha_larga(c.fecha_suscripcion), "GESTION": str(c.fecha_suscripcion.year),
        "FECHA_FIN_ANTERIOR": fecha_larga(c.fecha_fin_anterior) if c.fecha_fin_anterior else "", "NUEVA_FECHA_FIN": fecha_larga(c.fecha_fin),
        "FECHA_CONTRATO_PRINCIPAL": fecha_larga(p.fecha_suscripcion), "FECHA_INICIO_CONTRATO_PRINCIPAL": fecha_larga(p.fecha_inicio),
        "PLAZO_TOTAL_DIAS": str((c.fecha_fin - p.fecha_inicio).days + 1),
    }
    rep_nombre = cfg.rep_nombre or ent.mae_nombre
    v.update({
        "ENTIDAD_NIT": cfg.entidad_nit, "REPRESENTANTE_NOMBRE": rep_nombre, "REPRESENTANTE_CARGO": cfg.rep_cargo or ent.mae_cargo, "RPA_DESIGNACION": cfg.rpa_designacion,
        "CARGO_MAYUS": c.cargo.upper(), "NRO_ADENDA_2D": f"{nro:02d}" if nro else "", "FECHA_CONTRATO_PRINCIPAL_CORTA": f"{p.fecha_suscripcion:%d/%m/%Y}",
        "FECHA_FIN_PRINCIPAL": fecha_larga(pri_fin), "FECHA_FIN_PRINCIPAL_CORTA": f"{pri_fin:%d/%m/%Y}",
        "FECHA_FIN_ANTERIOR_CORTA": f"{c.fecha_fin_anterior:%d/%m/%Y}" if c.fecha_fin_anterior else "",
        "PLAZO_AMPLIADO_TEXTO": ", plazo ampliado " + " y ".join(f"por el Contrato modificatorio {a.nro_adenda} hasta el {a.fecha_fin:%d/%m/%Y}" for a in prev_ad) if prev_ad else "",
        "CODIGO_PROCESO_PRINCIPAL": contexto.get("codigo_proceso", ""),
    })
    for k, (_, _, _, dflt) in CAMPOS.items():
        v[k] = contexto.get(k.lower()) or dflt
    if not v["LUGAR_PRESTACION"]:
        v["LUGAR_PRESTACION"] = f"las oficinas de {ent.nombre}, en la ciudad de {ent.ciudad}" if ent.ciudad.strip() else ""
    if not v["REPRESENTANTE_FACULTAD"]:
        v["REPRESENTANTE_FACULTAD"] = cfg.rep_facultad
    opcionales = {"PLAZO_AMPLIADO_TEXTO", "FECHA_FIN_ANTERIOR_CORTA", "NRO_ADENDA_2D"}        # vacío es válido (no llevan [COMPLETAR])
    res = {k: (val if (str(val).strip() or k in opcionales) else f"[COMPLETAR: {k}]") for k, val in v.items()}
    if c.tipo != "ADENDA":
        res["FECHA_FIN_ANTERIOR"] = ""                  # sin sentido en un contrato principal
    return res


VAR_RE = re.compile(r"\{\{\s*([A-Za-z0-9_]+)\s*\}\}")


def marcadores(data: bytes) -> list[str]:
    """Marcadores {{VARIABLE}} encontrados en un .docx (cuerpo, tablas, encabezados y pies)."""
    d = docx.Document(io.BytesIO(data))
    out: set[str] = set()
    for p in _parrafos(d):
        out.update(m.upper() for m in VAR_RE.findall("".join(r.text for r in p.runs) or p.text))
    return sorted(out)


def _parrafos(d):
    def de_tabla(t):
        for row in t.rows:
            for cell in row.cells:
                yield from cell.paragraphs
                for tt in cell.tables:
                    yield from de_tabla(tt)
    yield from d.paragraphs
    for t in d.tables:
        yield from de_tabla(t)
    for s in d.sections:
        for part in (s.header, s.footer, s.first_page_header, s.first_page_footer):
            yield from part.paragraphs
            for t in part.tables:
                yield from de_tabla(t)


def _reemplazar(p, ctx):
    """Reemplaza marcadores aunque Word los haya partido en varios 'runs'; conserva el formato del primer run del marcador."""
    while True:
        runs = p.runs
        texto = "".join(r.text for r in runs)
        m = VAR_RE.search(texto)
        if not m:
            return
        valor = ctx.get(m.group(1).upper(), f"[COMPLETAR: {m.group(1).upper()}]")
        a, b, pos = m.start(), m.end(), 0
        primero = True
        for r in runs:
            ini, fin = pos, pos + len(r.text)
            pos = fin
            if fin <= a or ini >= b:
                continue
            antes, despues = r.text[: max(0, a - ini)], r.text[max(0, b - ini):] if b < fin else ""
            if primero:
                r.text = antes + valor + despues
                primero = False
            else:
                r.text = despues


def rellenar(data: bytes, ctx: dict[str, str]) -> bytes:
    d = docx.Document(io.BytesIO(data))
    for p in _parrafos(d):
        _reemplazar(p, ctx)
    out = io.BytesIO()
    d.save(out)
    return out.getvalue()


def elaborar_docx(db: Session, c: ContratoDoc) -> bytes:
    m = db.get(ContratoModelo, c.modelo_id) if c.modelo_id else None
    if not m:
        raise ReglaNegocio("El documento no tiene modelo asociado")
    return rellenar(m.archivo, variables(db, c))


# ----------------------------------------------------------------------------- consultas
def estado_vigencia(fin: date, hoy: date, alerta: int) -> str:
    if fin < hoy:
        return "VENCIDO"
    return "POR_VENCER" if (fin - hoy).days <= alerta else "VIGENTE"


def vencimientos(db: Session, hoy: date | None = None) -> list[dict]:
    """Contratos principales EMITIDOS con su fecha de fin vigente (incluye adendas) y el estado de vigencia."""
    hoy, cfg, out = hoy or date.today(), None, []
    cfg = get_config(db)
    for p in db.execute(select(ContratoDoc).where(ContratoDoc.tipo == "PRINCIPAL", ContratoDoc.estado == "EMITIDO")
                        .order_by(ContratoDoc.fecha_fin)).scalars().unique():
        fin = fin_vigente(db, p)
        pc = db.get(Contrato, p.contrato_id) if p.contrato_id else None
        if pc is not None and pc.fecha_baja:                                    # dado de baja: ya no corre
            continue
        out.append({"principal_id": p.id, "codigo": p.codigo, "empleado": p.empleado.nombre_completo, "ci": p.empleado.ci_completo, "modalidad": p.modalidad,
                    "cargo": p.cargo, "fin": fin.isoformat(), "dias": (fin - hoy).days, "estado": estado_vigencia(fin, hoy, cfg.dias_alerta),
                    "adendas": len(_cadena(db, p))})
    return sorted(out, key=lambda x: x["dias"])
