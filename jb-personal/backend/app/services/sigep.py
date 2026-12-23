"""Importación del «Reporte de Personal» del SIGEP (Excel).

El reporte del SIGEP es un registro de MOVIMIENTOS (una fila por alta, modificación, baja, contrato, adenda o
rescisión) de varias gestiones. Este módulo lo convierte en el historial de contratos (vigencias) de cada persona:

* Personal de planta (PER-PLA): «Alta» y «Modificación» abren una vigencia; «Baja» la cierra en la fecha efectiva.
  Se clasifica en PERMANENTE (sin fecha de fin, o cargos electos/designados) o EVENTUAL (con fecha de fin).
* Consultores individuales de línea (CON-…): «Registro Contrato» abre un contrato; «Adenda» lo amplía (se fusiona
  con el contrato anterior si es continua y de igual honorario); «Rescisión» lo cierra en la fecha efectiva.
* Se descartan los movimientos ANULADO / ELIMINADO.
* Cada vigencia se asigna a las gestiones (años) que cubre; así se puede separar al personal por gestión y la
  planilla de cada mes toma el contrato y el haber vigentes en ese mes.
"""
from __future__ import annotations

import hashlib
import io
import re
import unicodedata
from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

import openpyxl
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import audit
from ..models import Contrato, Empleado, UnidadOrganizacional

ESTADOS_VALIDOS = {"APROBADO", "CONCLUIDO", "AMPLIADO"}
CARGOS_PERMANENTES_DEF = "ALCALDE,CONCEJAL,SUB ALCALDE,SUBALCALDE,SECRETARIO MUNICIPAL,SECRETARIOS MUNICIPALES"
PARTIDA_DEF = {"PERMANENTE": "11000", "EVENTUAL": "12100", "CONSULTOR_LINEA": "25220"}

# columnas del reporte (nombre normalizado -> clave interna)
COLS = {
    "modalidad de contrat": "mod", "sub mod": "submod", "tipo de mov personal": "tipo", "no doc identif": "ci",
    "nombre completo": "nombre", "no doc designacion": "doc", "unidad org": "unidad", "cargo": "cargo_cod",
    "puesto": "puesto_cod", "descripcion puesto": "puesto", "fecha de incorporacion": "inicio",
    "fecha de baja": "fin", "estado": "estado", "fecha aprobacion": "aprob", "descripcion cargo": "cargo",
    "item": "item", "haber basico": "haber", "objeto": "objeto", "desc objeto": "desc_objeto",
    "monto ep": "monto", "memorandum": "nro_mov",
}


def _n(s) -> str:
    t = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", t)).strip()


def _fecha(v) -> date | None:
    if v in (None, ""):
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    s = str(v).strip()[:19]
    for f in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(s, f).date()
        except ValueError:
            pass
    return None


def _dt(v) -> datetime:
    if isinstance(v, datetime):
        return v
    f = _fecha(v)
    return datetime.combine(f, datetime.min.time()) if f else datetime.min


def _dec(v) -> Decimal:
    if v in (None, ""):
        return Decimal("0")
    try:
        return Decimal(str(v).replace(",", ".").strip())
    except InvalidOperation:
        return Decimal("0")


def _txt(v) -> str:
    return re.sub(r"\s+", " ", str(v if v is not None else "")).strip()


def partir_ci(valor) -> tuple[str, str]:
    """'1234567-1S' -> ('1234567', '1S'). El complemento va tras un guion."""
    s = _txt(valor).replace(" ", "")
    if "-" in s:
        a, b = s.split("-", 1)
        return a, b[:5]
    return s, ""


def partir_nombre(completo: str) -> tuple[str, str]:
    """El SIGEP entrega 'APELLIDOS NOMBRES' en un solo texto. Se separa con una regla práctica
    (el nombre completo mostrado en el sistema queda idéntico al del SIGEP; la separación es solo referencial)."""
    t = completo.split()
    n = len(t)
    if n <= 1:
        return completo, ""
    if n == 2:
        return t[0], t[1]
    if n == 3:
        return " ".join(t[:2]), t[2]
    return " ".join(t[:2]), " ".join(t[2:])


# --------------------------------------------------------------------------- lectura
def leer_filas(nombre: str, data: bytes) -> list[dict]:
    if not nombre.lower().endswith((".xlsx", ".xlsm")):
        raise ValueError("El reporte del SIGEP debe ser un archivo Excel (.xlsx)")
    try:
        ws = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True).worksheets[0]
    except Exception as e:
        raise ValueError(f"No se pudo abrir el Excel: {e}")
    todas = [list(r) for r in ws.iter_rows(values_only=True)]
    cab_i = next((i for i, r in enumerate(todas[:15]) if any(_n(c) == "no doc identif" for c in r)), None)
    if cab_i is None:
        raise ValueError("No parece un Reporte de Personal del SIGEP: no se encontró la columna «No. Doc. Identif.»")
    idx: dict[str, int] = {}
    for i, c in enumerate(todas[cab_i]):
        k = COLS.get(_n(c)) or next((v for kk, v in COLS.items() if _n(c).startswith(kk) and len(kk) > 8), None)
        if k and k not in idx:
            idx[k] = i
    faltan = [k for k in ("mod", "tipo", "ci", "nombre", "inicio", "fin", "estado", "haber") if k not in idx]
    if faltan:
        raise ValueError("Faltan columnas del reporte SIGEP: " + ", ".join(faltan))
    filas = []
    for n, r in enumerate(todas[cab_i + 1:], start=cab_i + 2):
        if not r or all(c in (None, "") for c in r):
            continue
        d = {k: (r[i] if i < len(r) else None) for k, i in idx.items()}
        d["_fila"] = n
        if not _txt(d.get("ci")) and not _txt(d.get("nombre")):
            continue
        filas.append(d)
    return filas


# --------------------------------------------------------------------------- construcción de vigencias
def _es_permanente_por_cargo(cargo: str, claves: list[str]) -> bool:
    c = _n(cargo)
    return any(k and _n(k) in c for k in claves)


def construir(filas: list[dict], claves_permanentes: str = CARGOS_PERMANENTES_DEF, hoy: date | None = None) -> dict:
    """Devuelve {'personas': {(ci, comp): {...}}, 'resumen': {...}, 'avisos': [...]}. No toca la base de datos."""
    hoy = hoy or date.today()
    claves = [x.strip() for x in claves_permanentes.split(",") if x.strip()]
    avisos: list[str] = []
    desc = defaultdict(int)
    grupos: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for f in filas:
        est = _txt(f.get("estado")).upper()
        if est not in ESTADOS_VALIDOS:
            desc[est or "SIN ESTADO"] += 1
            continue
        ci, comp = partir_ci(f.get("ci"))
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", ci or "-"):
            avisos.append(f"Fila {f['_fila']}: C.I. inválido ({_txt(f.get('ci'))!r}); se omitió")
            continue
        f["_ci"], f["_comp"] = ci, comp
        grupos[(ci, comp)].append(f)

    personas: dict[tuple[str, str], dict] = {}
    for key, movs in grupos.items():
        tramos: list[dict] = []
        pla = [m for m in movs if _txt(m.get("mod")).upper().startswith("PER")]
        con = [m for m in movs if not _txt(m.get("mod")).upper().startswith("PER")]
        # ---- planta: Alta / Modificación abren vigencia; Baja la cierra
        altas: dict[date, dict] = {}
        bajas: list[date] = []
        for m in pla:
            tipo = _n(m.get("tipo"))
            ini, fin = _fecha(m.get("inicio")), _fecha(m.get("fin"))
            if tipo.startswith("baja"):
                if fin:
                    bajas.append(fin)
                continue
            if not ini:
                avisos.append(f"Fila {m['_fila']}: {tipo or 'movimiento'} sin fecha de incorporación; se omitió")
                continue
            if ini not in altas or _dt(m.get("aprob")) >= _dt(altas[ini].get("aprob")):
                altas[ini] = m
        prev: dict | None = None
        for ini in sorted(altas):
            m = altas[ini]
            cargo = _txt(m.get("puesto")) or _txt(m.get("cargo"))
            fin = _fecha(m.get("fin"))
            perm = (fin is None) or _es_permanente_por_cargo(_txt(m.get("cargo")) + " " + cargo, claves)
            t = {"categoria": "PERMANENTE" if perm else "EVENTUAL", "inicio": ini, "fin": fin, "baja": None,
                 "haber": _dec(m.get("haber")), "cargo": cargo, "item": _txt(m.get("item")).split(".")[0],
                 "unidad": _txt(m.get("unidad")).split(".")[0], "doc": _txt(m.get("doc")), "origen_mov": _txt(m.get("tipo")),
                 "partida": PARTIDA_DEF["PERMANENTE" if perm else "EVENTUAL"], "nombre": _txt(m.get("nombre"))}
            if prev and (prev["fin"] is None or prev["fin"] >= ini):
                prev["fin"] = ini - timedelta(days=1)
            tramos.append(t)
            prev = t
        for d in sorted(set(bajas)):
            cand = [t for t in tramos if t["inicio"] <= d and (t["fin"] is None or t["fin"] > d)]
            if cand:
                t = max(cand, key=lambda x: x["inicio"])
                t["baja"] = d
        # ---- consultores: Registro Contrato / Adenda; Rescisión
        regs = []
        resc: list[date] = []
        for m in con:
            tipo = _n(m.get("tipo"))
            ini, fin = _fecha(m.get("inicio")), _fecha(m.get("fin"))
            if tipo.startswith("rescision"):
                if fin:
                    resc.append(fin)
                continue
            if not ini or not fin:
                avisos.append(f"Fila {m['_fila']}: {tipo or 'contrato'} sin fechas completas; se omitió")
                continue
            regs.append((ini, 0 if tipo.startswith("registro") else 1, _dt(m.get("aprob")), m))
        ctr: list[dict] = []
        for ini, _o, _a, m in sorted(regs, key=lambda x: (x[0], x[1], x[2])):
            fin, haber = _fecha(m.get("fin")), _dec(m.get("haber"))
            adenda = _n(m.get("tipo")).startswith("adenda")
            ult = ctr[-1] if ctr else None
            doc = _txt(m.get("doc"))
            if adenda and ult and ult["haber"] == haber and ult["inicio"] <= ini <= ult["fin"] + timedelta(days=1):
                ult["fin"] = max(ult["fin"], fin)
                ult["adendas"] += 1
                if doc and doc not in ult["doc"]:
                    ult["doc"] = (ult["doc"] + " | " + doc)[:60]
                continue
            if ult and ult["fin"] >= ini and ult["inicio"] < ini:
                ult["fin"] = ini - timedelta(days=1)
            partida = re.sub(r"\D", "", _txt(m.get("objeto")))[:5] or PARTIDA_DEF["CONSULTOR_LINEA"]
            ctr.append({"categoria": "CONSULTOR_LINEA", "inicio": ini, "fin": fin, "baja": None, "haber": haber,
                        "cargo": _txt(m.get("puesto")) or _txt(m.get("cargo")) or "Consultor en línea", "item": "",
                        "unidad": _txt(m.get("unidad")).split(".")[0], "doc": doc, "adendas": 0,
                        "origen_mov": _txt(m.get("tipo")), "partida": partida, "nombre": _txt(m.get("nombre"))})
        for d in sorted(set(resc)):
            cand = [t for t in ctr if t["inicio"] <= d <= t["fin"]]
            if cand:
                t = max(cand, key=lambda x: x["inicio"])
                if d < t["fin"]:
                    t["baja"] = d
        tramos += ctr
        for t in tramos:
            if t["haber"] <= 0:
                avisos.append(f"{key[0]}: vigencia {t['inicio']} sin haber/honorario válido; se omitió")
        tramos = [t for t in tramos if t["haber"] > 0]
        if not tramos:
            continue
        tramos.sort(key=lambda t: t["inicio"])
        nombre = tramos[-1]["nombre"] or next((_txt(m.get("nombre")) for m in movs if _txt(m.get("nombre"))), "")
        personas[key] = {"ci": key[0], "complemento": key[1], "nombre": nombre, "tramos": tramos}

    # ---- gestiones
    anio_max = max([t["inicio"].year for p in personas.values() for t in p["tramos"]] +
                   [(t["baja"] or t["fin"]).year for p in personas.values() for t in p["tramos"] if (t["baja"] or t["fin"])] + [hoy.year])
    por_gestion: dict[int, dict] = {}
    for p in personas.values():
        ultimo: dict[int, dict] = {}                     # por gestión: la vigencia más reciente de esa gestión
        for t in p["tramos"]:
            t["gestiones"] = list(range(t["inicio"].year, ((t["baja"] or t["fin"]) or date(anio_max, 12, 31)).year + 1))
            for g in t["gestiones"]:
                if g not in ultimo or t["inicio"] >= ultimo[g]["inicio"]:
                    ultimo[g] = t
        for g, t in ultimo.items():
            e = por_gestion.setdefault(g, {"personal": 0, "PERMANENTE": 0, "EVENTUAL": 0, "CONSULTOR_LINEA": 0})
            e["personal"] += 1
            e[t["categoria"]] += 1
    resumen_gestion = {g: {"personal": e["personal"], "permanente": e["PERMANENTE"], "eventual": e["EVENTUAL"],
                           "consultor_linea": e["CONSULTOR_LINEA"]} for g, e in sorted(por_gestion.items())}
    return {"personas": personas, "por_gestion": resumen_gestion, "descartadas": dict(desc), "avisos": avisos,
            "filas": len(filas), "validas": len(filas) - sum(desc.values())}


# --------------------------------------------------------------------------- vista previa e importación
def analizar(nombre: str, data: bytes, claves_permanentes: str = CARGOS_PERMANENTES_DEF) -> dict:
    filas = leer_filas(nombre, data)
    r = construir(filas, claves_permanentes)
    cat = defaultdict(int)
    for p in r["personas"].values():
        for t in p["tramos"]:
            cat[t["categoria"]] += 1
    return {"archivo": nombre, "sha256": hashlib.sha256(data).hexdigest(), "filas": r["filas"], "movimientos_validos": r["validas"],
            "descartadas": r["descartadas"], "personas": len(r["personas"]),
            "vigencias": sum(len(p["tramos"]) for p in r["personas"].values()),
            "vigencias_por_tipo": {"permanente": cat["PERMANENTE"], "eventual": cat["EVENTUAL"], "consultor_linea": cat["CONSULTOR_LINEA"]},
            "gestiones": [{"gestion": g, **v} for g, v in r["por_gestion"].items()], "avisos": r["avisos"][:60],
            "avisos_total": len(r["avisos"])}


def _unidad(db: Session, cache: dict, cod: str) -> UnidadOrganizacional | None:
    if not cod:
        return None
    u = cache.get(cod)
    if u is None:
        u = db.execute(select(UnidadOrganizacional).where(UnidadOrganizacional.codigo == cod)).scalars().first()
        if u is None:
            nombre = f"Unidad SIGEP {cod}"
            u = db.execute(select(UnidadOrganizacional).where(UnidadOrganizacional.nombre == nombre)).scalars().first()
            if u is None:
                u = UnidadOrganizacional(nombre=nombre, codigo=cod)
                db.add(u)
                db.flush()
        cache[cod] = u
    return u


def importar(db: Session, nombre: str, data: bytes, usuario: str, gestiones: list[int] | None = None,
             claves_permanentes: str = CARGOS_PERMANENTES_DEF, hoy: date | None = None) -> dict:
    hoy = hoy or date.today()
    filas = leer_filas(nombre, data)
    r = construir(filas, claves_permanentes, hoy)
    sel = set(gestiones or [])
    cache_u: dict = {}
    res = {"personas_creadas": 0, "personas_actualizadas": 0, "contratos_creados": 0, "contratos_actualizados": 0,
           "contratos_omitidos": 0, "personas_omitidas": 0, "avisos": r["avisos"][:60]}
    codigos_usados = {c for (c,) in db.execute(select(Empleado.codigo)).all()}
    for key, p in r["personas"].items():
        tramos = [t for t in p["tramos"] if not sel or sel.intersection(t["gestiones"])]
        if not tramos:
            res["personas_omitidas"] += 1
            continue
        emp = db.execute(select(Empleado).where(Empleado.ci == p["ci"], Empleado.complemento == p["complemento"])).scalars().first()
        ult = tramos[-1]
        if emp is None:
            ap, nm = partir_nombre(p["nombre"])
            codigo = p["ci"] if p["ci"] not in codigos_usados else f"{p['ci']}-{p['complemento'] or 'S'}"
            if codigo in codigos_usados:
                res["avisos"].append(f"{p['ci']}: el código de reloj ya existe; se omitió la persona")
                res["personas_omitidas"] += 1
                continue
            codigos_usados.add(codigo)
            emp = Empleado(codigo=codigo, ci=p["ci"], complemento=p["complemento"], apellidos=ap, nombres=nm or "-")
            db.add(emp)
            res["personas_creadas"] += 1
        else:
            res["personas_actualizadas"] += 1
        emp.cargo = ult["cargo"][:200] or emp.cargo
        un = _unidad(db, cache_u, ult["unidad"])
        if un:
            emp.unidad = un
        db.flush()
        for t in tramos:
            c = next((x for x in emp.contratos if x.fecha_inicio == t["inicio"] and x.modalidad == t["categoria"]), None)
            nuevo = c is None
            if nuevo:
                c = Contrato(empleado_id=emp.id, fecha_inicio=t["inicio"], modalidad=t["categoria"], haber_basico=t["haber"])
                db.add(c)
            elif c.origen != "SIGEP":
                res["contratos_omitidos"] += 1          # un contrato cargado a mano no se sobrescribe
                continue
            c.haber_basico, c.partida = t["haber"], t["partida"]
            c.fecha_fin = t["fin"]
            c.fecha_baja = t["baja"]
            c.causal_baja = (c.causal_baja or "OTRO") if t["baja"] else ""
            c.aplica_aporte = t["categoria"] != "CONSULTOR_LINEA"
            c.nro_documento = t["doc"][:60]
            c.origen, c.item, c.cargo = "SIGEP", t["item"][:10], t["cargo"][:200]
            res["contratos_creados" if nuevo else "contratos_actualizados"] += 1
        db.flush()
        db.refresh(emp)
        emp.activo = any((c.fecha_baja or c.fecha_fin) is None or (c.fecha_baja or c.fecha_fin) >= hoy for c in emp.contratos)
    audit.registrar(db, usuario, "IMPORTAR_SIGEP", "empleado", "",
                    {"archivo": nombre, "sha256": hashlib.sha256(data).hexdigest()[:16], "gestiones": sorted(sel),
                     **{k: v for k, v in res.items() if k != "avisos"}})
    res["gestiones"] = [{"gestion": g, **v} for g, v in r["por_gestion"].items() if not sel or g in sel]
    return res


# --------------------------------------------------------------------------- consultas por gestión
def personal_por_gestion(db: Session, gestion: int) -> list[tuple[Empleado, Contrato]]:
    """Personas con al menos un contrato vigente durante la gestión (con su último contrato de esa gestión)."""
    ini, fin = date(gestion, 1, 1), date(gestion, 12, 31)
    out = []
    for e in db.execute(select(Empleado).order_by(Empleado.apellidos, Empleado.nombres)).scalars().unique():
        cs = [c for c in e.contratos if c.fecha_inicio <= fin and ((c.fecha_baja or c.fecha_fin) is None or (c.fecha_baja or c.fecha_fin) >= ini)]
        if cs:
            out.append((e, max(cs, key=lambda c: c.fecha_inicio)))
    return out


def resumen_gestiones(db: Session) -> list[dict]:
    anios: set[int] = set()
    hoy = date.today()
    for c in db.execute(select(Contrato)).scalars():
        anios.update(range(c.fecha_inicio.year, (c.fecha_baja or c.fecha_fin or hoy).year + 1))
    res = []
    for g in sorted(anios):
        lst = personal_por_gestion(db, g)
        cnt = defaultdict(int)
        for _e, c in lst:
            cnt[c.modalidad] += 1
        res.append({"gestion": g, "personal": len(lst), "permanente": cnt["PERMANENTE"], "eventual": cnt["EVENTUAL"],
                    "consultor_linea": cnt["CONSULTOR_LINEA"]})
    return res


def reporte_gestiones_xlsx(db: Session, gestiones: list[int] | None = None) -> bytes:
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    resumen = resumen_gestiones(db)
    ws = wb.create_sheet("Resumen")
    ws.append(["Gestión", "Personal", "Permanente", "Eventual", "Consultor en línea"])
    for r in resumen:
        ws.append([r["gestion"], r["personal"], r["permanente"], r["eventual"], r["consultor_linea"]])
    nm = {"PERMANENTE": "Permanente", "EVENTUAL": "Eventual", "CONSULTOR_LINEA": "Consultor en línea"}
    for r in resumen:
        if gestiones and r["gestion"] not in gestiones:
            continue
        ws = wb.create_sheet(str(r["gestion"]))
        ws.append(["C.I.", "Apellidos y nombres", "Cargo", "Unidad", "Tipo de personal", "Haber / Honorario", "Inicio", "Fin", "Baja efectiva", "N° documento"])
        for e, c in personal_por_gestion(db, r["gestion"]):
            ws.append([e.ci_completo, e.nombre_completo, c.cargo or e.cargo, e.unidad.nombre if e.unidad else "", nm[c.modalidad],
                       float(c.haber_basico), c.fecha_inicio, c.fecha_fin, c.fecha_baja, c.nro_documento])
    for w in wb.worksheets:
        for cell in w[1]:
            cell.font = openpyxl.styles.Font(bold=True)
        for i, ancho in enumerate([14, 36, 36, 24, 18, 16, 12, 12, 14, 30], 1):
            w.column_dimensions[openpyxl.utils.get_column_letter(i)].width = ancho
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()
