"""Normalización de planillas salariales (v1.6).

Toma una CARPETA con varios archivos Excel de estructura similar (distinta numeración, uno o varios meses, una o varias hojas por archivo) y los
consolida en UNA tabla plana. La última columna es siempre «Mes de la planilla».

Cómo se resuelve la variabilidad de los archivos (sin plantilla fija):
  * cabecera: la fila con más textos y palabras propias de una planilla (nombre, cargo, haber, líquido…); admite cabecera de 2 filas (grupo + subtítulo);
  * filas de título / subtotal / total / cabecera repetida / grupos («PERSONAL DE PLANTA», «CATEGORÍA PROGRAMÁTICA: …») se reconocen y no se mezclan con los datos;
    una fila-grupo con una categoría programática se propaga a las filas siguientes;
  * columnas: se unen por su nombre normalizado (sin tildes ni mayúsculas) y se reconocen sinónimos de las columnas de identidad
    (Nº, CI, Nombre, Cargo, Ítem, Categoría programática, Programa/Proyecto/Actividad);
  * mes: se busca en el título de la hoja, el nombre de la hoja, el nombre del archivo y, si existe, en una columna «Mes»;
  * apertura programática: se normaliza (000.0.001) y se relaciona con el Reporte 7 para agregar su denominación (y con los programas importados)."""
from __future__ import annotations

import re
from datetime import datetime
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from app.etl.keys import cat_prg_from_parts, norm_cat_prg
from app.utils.numfmt import clean_text, norm_key, parse_amount, strip_accents

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
_ABREV = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6, "jul": 7, "ago": 8, "sep": 9, "set": 9, "oct": 10, "nov": 11, "dic": 12}
_MES_LARGO = {m: i + 1 for i, m in enumerate(MESES)} | {"setiembre": 9}

COL_MES = "Mes de la planilla"
IDENT = {                                   # campo -> (encabezado de salida, sinónimos normalizados con norm_key)
    "nro": ("N° en la planilla", {"n", "nro", "no", "num", "numero", "correlativo", "nrocorrelativo", "norden", "nroorden", "orden"}),
    "ci": ("CI / Documento", {"ci", "cedula", "cedulaidentidad", "ceduladeidentidad", "ceduladeidentidadci", "cideidentidad", "nrodeci", "documento", "ndocumento", "nrodocumento", "cinit",
                                "carnet", "carnetidentidad", "docdeidentificacion", "docidentificacion", "documentodeidentidad", "nrocedula", "ndecedula", "cedulaidentidad"}),
    "nombre": ("Nombre o Razón Social", {"nombre", "nombres", "nombrecompleto", "nombreyapellido", "nombresyapellidos", "apellidosynombres", "apellidosnombres",
                                         "apellidoynombre", "apellidonombre", "nombreorazonsocial", "funcionario", "empleado", "trabajador", "personal",
                                         "nombredelfuncionario", "nombredeltrabajador", "nombreyapellidos", "apellidoypaterno"}),
    "cargo": ("Cargo", {"cargo", "cargofuncion", "denominaciondelcargo", "denominacioncargo", "puesto", "cargodesempenado", "puestoorganizfuncioncontratos", "puestoorganizfuncion", "puestoorganizacional", "funcion", "cargoquedesempena"}),
    "item": ("Ítem", {"item", "nroitem", "nitem", "codigoitem", "itemcargo", "noitem", "numeroitem"}),
    "cat_prg": ("Categoría Programática (origen)", {"categoriaprogramatica", "catprg", "catprog", "categoriaprog", "aperturaprogramatica", "estructuraprogramatica",
                                                    "programatica", "categoria", "apertura", "catprgpryact", "prgpryact", "cat"}),
    "prg": ("Programa (columna de origen)", {"prg", "programa", "cod programa", "codprograma"}),
    "pry": ("Proyecto (columna de origen)", {"pry", "proyecto", "codproyecto"}),
    "act": ("Actividad (columna de origen)", {"act", "actividad", "codactividad"}),
    "cuenta": ("Nro. Cuenta Bancaria", {"nrocuentabancaria", "cuentabancaria", "nrocuenta", "cuenta", "ncuenta"}),
    "nac": ("Nacionalidad", {"nacionalidad"}),
    "fnac": ("Fecha de Nacimiento", {"fechadenac", "fechadenacimiento", "fechanac", "fnacimiento"}),
    "dias": ("Días trabajados", {"diastrab", "diastrabajados", "dias", "diaslaborados"}),
    "mes": ("Mes (columna de origen)", {"mes", "periodo", "mesdelaplanilla", "mesplanilla", "mespagado", "meslaborado", "mescorrespondiente"}),
}
_SIN = {k: v[1] for k, v in IDENT.items()}
CLAVES_CAB = ["nombre", "apellido", "cargo", "haber", "basico", "liquido", "total", "descuento", "aporte", "dias", "item", "categoria", "apertura", "sueldo",
              "ganado", "bono", "afp", "rciva", "nit", "cedula", "ci", "fecha", "ingreso", "cuenta", "banco", "retencion", "pagable", "planilla"]
_TOTAL_RE = re.compile(r"^\s*(sub\s*)?total(es)?\b|^\s*suma(s)?\b|^\s*gran\s+total", re.I)
_CAT_TXT = re.compile(r"(\d{1,3})\s*[.\-/ ]\s*(\d{1,14})\s*[.\-/ ]\s*(\d{1,4})")
_EXT = {".xlsx", ".xlsm", ".xls"}


@dataclass
class Resultado:
    df: pd.DataFrame
    resumen: pd.DataFrame                    # una fila por archivo/hoja leída
    avisos: list[str] = field(default_factory=list)
    stats: dict = field(default_factory=dict)


META_COLS = ["Entidad (código)", "Planilla Nº", "Tipo de planilla", "Modalidad", "Periodo de pago (Del)", "Periodo de pago (Al)", "Estado de la planilla", "Fecha de elaboración"]
EST_COLS = ["UE", "Programa", "Proyecto", "Actividad", "Fuente", "Organismo"]
FECHAS = {"Periodo de pago (Del)", "Periodo de pago (Al)", "Fecha de elaboración", "Fecha de Nacimiento"}


# --------------------------------------------------------------------------------------------- mes
def _mes_en_texto(txt, gestion: int, abreviado: bool = False) -> str | None:
    """'MARZO 2026' | 'mes de marzo' | '03/2026' | '2026-03' | 'planilla_mar_26' -> 'Marzo 2026' (año por defecto: la gestión)."""
    if txt is None:
        return None
    t = str(txt)
    low = t.lower()
    for pat in (r"(20\d{2})\s*[-_/.]\s*(0?[1-9]|1[0-2])(?!\d)", ):
        m = re.search(pat, low)
        if m:
            return f"{MESES[int(m.group(2)) - 1].capitalize()} {m.group(1)}"
    m = re.search(r"(?<!\d)(0?[1-9]|1[0-2])\s*[-_/.]\s*(20\d{2})", low)
    if m:
        return f"{MESES[int(m.group(1)) - 1].capitalize()} {m.group(2)}"
    toks = re.split(r"[^a-záéíóúñ0-9]+", low)
    for i, tk in enumerate(toks):
        mes = _MES_LARGO.get(tk) or (_ABREV.get(tk) if abreviado and len(tk) == 3 else None)
        if mes:
            anio = None
            for nxt in toks[i + 1:i + 3]:
                if re.fullmatch(r"20\d{2}", nxt):
                    anio = int(nxt); break
                if re.fullmatch(r"\d{2}", nxt) and 20 <= int(nxt) <= 40:
                    anio = 2000 + int(nxt); break
            return f"{MESES[mes - 1].capitalize()} {anio or gestion}"
    return None


def _clave_mes(m: str) -> tuple:
    if not m or " " not in m:
        return (9999, 99)
    a, y = m.rsplit(" ", 1)
    try:
        return (int(y), MESES.index(a.lower()) + 1)
    except ValueError:
        return (9999, 99)


# --------------------------------------------------------------------------------------------- utilidades
def _natural(p: Path):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", p.name)]


def _es_texto(c) -> bool:
    return isinstance(c, str) and c.strip() != "" and parse_amount(c) is None


def _vals(row) -> list:
    return [v for _, _, v in row]


def _cargar_hojas(path: Path):
    """Itera (nombre_hoja, filas) de cada hoja visible. Cada fila es una lista de celdas (col_ini, col_fin, valor) SOLO de las celdas con contenido:
    una celda combinada se conserva una vez, con su rango de columnas (así se alinean cabecera y datos aunque se combinen distinto)."""
    if path.suffix.lower() in (".xlsx", ".xlsm"):
        import openpyxl
        wb = openpyxl.load_workbook(path, data_only=True)
        for ws in wb.worksheets:
            if ws.sheet_state != "visible":
                continue
            fin = {(r.min_row, r.min_col): r.max_col for r in ws.merged_cells.ranges}
            rows = []
            for row in ws.iter_rows():
                r = []
                for c in row:
                    v = c.value
                    if v is None or (isinstance(v, str) and not v.strip()):
                        continue
                    r.append((c.column - 1, fin.get((c.row, c.column), c.column) - 1, v))
                rows.append(r)
            yield ws.title, rows
        wb.close()
    else:
        for name, df in pd.read_excel(path, sheet_name=None, header=None, engine="xlrd").items():
            rows = [[(j, j, v) for j, v in enumerate(r) if v is not None and not (isinstance(v, float) and pd.isna(v)) and not (isinstance(v, str) and not v.strip())]
                    for r in df.values.tolist()]
            yield str(name), rows


def _a_fecha(v):
    if isinstance(v, (datetime, pd.Timestamp)):
        return pd.Timestamp(v)
    if isinstance(v, str):
        t = pd.to_datetime(v.strip(), dayfirst=True, errors="coerce")
        return None if pd.isna(t) else t
    return None


def _clave_texto(t: str) -> str:
    return re.sub(r"[^a-z0-9]", "", strip_accents(str(t)).lower())


def _es_etiqueta(t) -> bool:
    if not isinstance(t, str):
        return False
    t = t.strip()
    return t.endswith(":") or bool(re.search(r":\s*(del|desde)\s*$", t, re.I)) or _clave_texto(t) in ("al", "tipo")


def _etiqueta(t: str) -> str | None:
    k = _clave_texto(t)
    for pref, nombre in (("entidades", "Entidad (código)"), ("planilla", "Planilla Nº"), ("tipo", "Tipo de planilla"), ("modalidad", "Modalidad"),
                         ("periodo", "Periodo de pago (Del)"), ("estado", "Estado de la planilla"), ("fechaelaboracion", "Fecha de elaboración"),
                         ("mes", "Mes (según el reporte)"), ("totalfuncionarios", "__funcionarios"), ("proyecto", "Proyecto"), ("programa", "Programa"),
                         ("actividad", "Actividad"), ("fuente", "Fuente"), ("organismo", "Organismo")):
        if k.startswith(pref):
            return nombre
    if k == "al":
        return "Periodo de pago (Al)"
    if k == "ue":
        return "UE"
    return None


def _pares(row) -> dict:
    """«Etiqueta:» + valor de la celda siguiente -> {nombre normalizado: valor}. Sirve para Planilla Nº, Tipo, Modalidad, Periodo de pago, UE, Programa…"""
    out = {}
    for k, (_, _, v) in enumerate(row):
        if not _es_etiqueta(v):
            continue
        lab = _etiqueta(v)
        if not lab:
            continue
        for _, _, vb in row[k + 1:]:
            if _es_etiqueta(vb):
                break
            out[lab] = vb
            break
    return out


def _norm_codigo(v):
    if v is None:
        return None
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    t = str(v).strip()
    if re.fullmatch(r"\d+\.0+", t):
        t = t.split(".")[0]
    return t


# --------------------------------------------------------------------------------------------- cabecera
def _puntaje_cab(row) -> int:
    v = _vals(row)
    textos = [c for c in v if _es_texto(c)]
    if len(textos) < 4:
        return 0
    hits = sum(any(k in norm_key(c) for k in CLAVES_CAB) for c in textos)
    return len(set(norm_key(t) for t in textos)) + 3 * hits


def _fila_cabecera(rows) -> int:
    best, bi = 0, -1
    for i, r in enumerate(rows[:45]):
        sc = _puntaje_cab(r)
        if sc > best:
            best, bi = sc, i
    return bi


def _anclas(rows, hi: int):
    """Anclas de columna [{c0, c1, name}] y primera fila de datos. Cabecera de 2 filas (grupo + subtítulo): el subtítulo da el nombre y el grupo desambigua."""
    top = rows[hi]
    nxt = rows[hi + 1] if hi + 1 < len(rows) else []
    vn = _vals(nxt)
    dos = (len(vn) >= 2 and sum(_es_texto(c) for c in vn) >= 0.7 * len(vn) and not any(_es_etiqueta(c) for c in vn)
           and not any(isinstance(c, (int, float, datetime)) and not isinstance(c, bool) for c in vn))
    if not dos:
        return [dict(c0=a, c1=b, name=clean_text(v)) for a, b, v in top], hi + 1
    tops = sorted(top, key=lambda c: c[0])
    anclas = []
    nombres_hijo: dict[str, int] = {}
    for a, b, v in nxt:
        nombres_hijo[norm_key(v)] = nombres_hijo.get(norm_key(v), 0) + 1
    for k, (a, b, v) in enumerate(tops):
        lim = tops[k + 1][0] if k + 1 < len(tops) else 10 ** 6
        hijos = [h for h in nxt if a <= h[0] < lim]
        if not hijos:
            anclas.append(dict(c0=a, c1=b, name=clean_text(v)))
        for h in hijos:
            nm = clean_text(h[2])
            if nombres_hijo[norm_key(h[2])] > 1 and norm_key(v) != norm_key(h[2]):
                nm = f"{clean_text(v)} {nm}"
            anclas.append(dict(c0=h[0], c1=h[1], name=nm))
    # hijos sin ningún grupo a la izquierda
    ya = {(x["c0"]) for x in anclas}
    for a, b, v in nxt:
        if a not in ya:
            anclas.append(dict(c0=a, c1=b, name=clean_text(v)))
    return sorted(anclas, key=lambda x: x["c0"]), hi + 2


def _asignar(row, anclas) -> dict[int, object]:
    """Cada valor va a la columna cuyo rango (cabecera) contiene su centro; si no, a la más cercana."""
    out: dict[int, object] = {}
    for c0, c1, v in row:
        cen = (c0 + c1) / 2
        best = None
        for j, a in enumerate(anclas):
            if a["c0"] <= cen <= a["c1"] and (best is None or a["c1"] - a["c0"] < anclas[best]["c1"] - anclas[best]["c0"]):
                best = j
        if best is None:
            best = min(range(len(anclas)), key=lambda j: abs((anclas[j]["c0"] + anclas[j]["c1"]) / 2 - cen))
        out.setdefault(best, v)
    return out


def _campo_ident(nombre: str | None) -> str | None:
    k = norm_key(nombre)
    if not k:
        return None
    for campo, sinonimos in _SIN.items():
        if k in {norm_key(s) for s in sinonimos}:
            return campo
    return None


def _mes_periodo(d) -> str:
    return f"{MESES[d.month - 1].capitalize()} {d.year}"


# --------------------------------------------------------------------------------------------- una hoja
def _leer_hoja(rows, archivo: str, hoja: str, gestion: int) -> tuple[list[dict], dict]:
    hi = _fila_cabecera(rows)
    info = dict(archivo=archivo, hoja=hoja, filas=0, mes=None, fuente_mes=None, planilla=None, tipo=None, modalidad=None, periodo=None,
                funcionarios=None, control="", observacion="")
    if hi < 0:
        info["observacion"] = "no se reconoció una cabecera de planilla (hoja omitida)"
        return [], info
    anclas, d0 = _anclas(rows, hi)
    nombres = [a["name"] for a in anclas]
    meta: dict = {}
    for r in rows[:hi]:
        meta.update(_pares(r))
    ctx = dict(meta)
    del_, al_ = _a_fecha(meta.get("Periodo de pago (Del)")), _a_fecha(meta.get("Periodo de pago (Al)"))
    # ---- mes: período de pago > «Mes:» > título > nombre de hoja > nombre de archivo
    titulo = " ".join(str(v) for r in rows[:hi] for v in _vals(r) if isinstance(v, str) and not _es_etiqueta(v))
    mes = fuente = None
    if del_ is not None:
        mes, fuente = _mes_periodo(del_), "período de pago"
        if al_ is not None and (al_.year, al_.month) != (del_.year, del_.month):
            info["observacion"] = "el período de pago abarca más de un mes: se usó el mes de inicio"
    if not mes and meta.get("Mes (según el reporte)"):
        mes = _mes_en_texto(str(meta["Mes (según el reporte)"]), gestion, True)
        fuente = "«Mes» del reporte" if mes else None
    for txt, ab, f in ((titulo, False, "título de la hoja"), (hoja, True, "nombre de la hoja"), (Path(archivo).stem, True, "nombre del archivo")):
        if mes:
            break
        mes = _mes_en_texto(txt, gestion, ab)
        fuente = f if mes else None
    if not mes:
        for r in rows[:hi + 3]:
            for v in _vals(r):
                if isinstance(v, str) and (mm := _mes_en_texto(v, gestion)):
                    mes, fuente = mm, "texto de la hoja"; break
            if mes:
                break
    info.update(mes=mes, fuente_mes=fuente, planilla=_norm_codigo(meta.get("Planilla Nº")), tipo=meta.get("Tipo de planilla"), modalidad=meta.get("Modalidad"),
                periodo=(f"{del_:%d/%m/%Y} al {al_:%d/%m/%Y}" if del_ is not None and al_ is not None else None))
    cat_ctx = None
    for r in rows[:hi]:
        for v in _vals(r):
            if isinstance(v, str) and (m := _CAT_TXT.search(v)):
                cat_ctx = norm_cat_prg(".".join(m.groups())) or cat_ctx
    claves, vistos = [], {}
    for j, n in enumerate(nombres):
        if not n:
            claves.append(None); continue
        campo = _campo_ident(n)
        k = campo or norm_key(n) or f"col{j}"
        vistos[k] = vistos.get(k, 0) + 1
        claves.append((f"{k}__{vistos[k]}", f"{n} ({vistos[k]})") if vistos[k] > 1 else (k, n))
    hdr_keys = {norm_key(n) for n in nombres if n}
    out: list[dict] = []
    grupo = None
    totales = None
    for ri in range(d0, len(rows)):
        row = rows[ri]
        v = _vals(row)
        if not v:
            continue
        txt = [x for x in v if isinstance(x, str)]
        if txt and _clave_texto(txt[0]).startswith("totalfuncionarios"):
            nums = [parse_amount(x) for x in v[1:] if parse_amount(x) is not None]
            info["funcionarios"] = int(nums[0]) if nums else None
            continue
        if any(_TOTAL_RE.match(t) for t in txt[:3]):
            if txt and re.match(r"^\s*totales\s*:", txt[0], re.I):
                totales = _asignar(row, anclas)
            continue
        if sum(norm_key(t) in hdr_keys for t in txt) >= 3:                 # cabecera repetida por salto de página
            continue
        if sum(_es_etiqueta(t) for t in txt) >= 2:                          # UE / Programa / Proyecto / Actividad / Fuente / Organismo
            ctx.update(_pares(row)); continue
        if len(v) <= 2:                                                     # fila de título / grupo / apertura
            t = " ".join(txt)
            m = _CAT_TXT.search(t)
            if m and (cc := norm_cat_prg(".".join(m.groups()))):
                cat_ctx = cc
            elif txt and not any(isinstance(c, (int, float)) for c in v):
                grupo = clean_text(t)
            continue
        if len(v) < 3 or not any(isinstance(c, str) for c in v) or not any(parse_amount(c) is not None for c in v):
            continue
        rec: dict = {"__fila": ri + 1}
        for j, val in _asignar(row, anclas).items():
            kc = claves[j]
            if kc is not None:
                rec[kc[0]] = (clean_text(val) if isinstance(val, str) else val, kc[1])
        rec["__cat_ctx"], rec["__grupo"], rec["__mes_hoja"], rec["__ctx"] = cat_ctx, grupo, mes, dict(ctx)
        out.append(rec)
    info["filas"] = len(out)
    # ---- control: la suma de las filas debe coincidir con la fila «Totales :» del reporte y con «Total Funcionarios»
    obs = []
    if totales:
        difs = []
        for j, val in totales.items():
            tv = parse_amount(val)
            if tv is None or claves[j] is None:
                continue
            ssum = sum(x for r in out if claves[j][0] in r and (x := parse_amount(r[claves[j][0]][0])) is not None)
            if abs(ssum - tv) > 0.05:
                difs.append(f"{claves[j][1]}: filas {ssum:,.2f} vs «Totales» {tv:,.2f}")
        obs.append("✔ las filas cuadran con «Totales»" if not difs else "⚠ " + "; ".join(difs[:3]))
    if info["funcionarios"] is not None:
        obs.append("✔ funcionarios coincide" if info["funcionarios"] == len(out) else f"⚠ «Total Funcionarios» {info['funcionarios']} ≠ filas {len(out)}")
    info["control"] = " · ".join(obs)
    if not out:
        info["observacion"] = "sin filas de datos"
    elif not mes:
        info["observacion"] = "no se encontró el mes (revise período de pago, título, hoja o archivo)"
    return out, info


# --------------------------------------------------------------------------------------------- consolidación
def consolidar_carpeta(carpeta: str | Path, r7: pd.DataFrame | None = None, programas: dict | None = None, gestion: int | None = None,
                       recursivo: bool = False, log=lambda s: None, fuentes: dict | None = None, organismos: dict | None = None) -> Resultado:
    """Une todos los Excel de la carpeta en una sola tabla plana. r7: DataFrame con cat_prg y desc_cat_prg (Reporte 7)."""
    carpeta = Path(carpeta)
    if not carpeta.is_dir():
        raise ValueError(f"No existe la carpeta: {carpeta}")
    gestion = int(gestion or pd.Timestamp.today().year)
    arch = sorted((p for p in (carpeta.rglob("*") if recursivo else carpeta.iterdir())
                   if p.is_file() and p.suffix.lower() in _EXT and not p.name.startswith("~$")), key=_natural)
    if not arch:
        raise ValueError("La carpeta no contiene archivos Excel (.xlsx, .xlsm, .xls).")
    avisos: list[str] = []
    recs: list[dict] = []
    infos: list[dict] = []
    for p in arch:
        try:
            for hoja, rows in _cargar_hojas(p):
                r, info = _leer_hoja(rows, p.name, hoja, gestion)
                infos.append(info)
                for x in r:
                    x["__archivo"], x["__hoja"] = p.name, hoja
                recs.extend(r)
                log(f"  {p.name} · «{hoja}»: {info['filas']} filas · {info['mes'] or 'sin mes'}" + (f" ({info['fuente_mes']})" if info['fuente_mes'] else "")
                    + (f" · {info['control']}" if info["control"] else "") + (f" · ⚠ {info['observacion']}" if info["observacion"] else ""))
        except Exception as e:  # noqa: BLE001
            infos.append(dict(archivo=p.name, hoja="—", filas=0, mes=None, fuente_mes=None, planilla=None, tipo=None, modalidad=None, periodo=None,
                              funcionarios=None, control="", observacion=f"no se pudo leer: {e}"))
            avisos.append(f"{p.name}: no se pudo leer ({e})")
    if not recs:
        raise ValueError("No se encontró ninguna fila de planilla. Verifique que los archivos tengan cabeceras como Nombre, Cargo, Haber básico, Líquido pagable…")
    # ---- columnas de la tabla de origen: identidad + resto en orden de aparición
    nombre_col: dict[str, str] = {}
    orden: list[str] = []
    for r in recs:
        for k, v in r.items():
            if not k.startswith("__") and k not in nombre_col:
                nombre_col[k] = v[1]; orden.append(k)
    ident_keys = [k for k in IDENT if k in nombre_col]
    ident_out = {k: IDENT[k][0] for k in ident_keys}
    otros = [k for k in orden if k not in IDENT]
    meta_pres = [c for c in META_COLS + EST_COLS if any(c in r["__ctx"] for r in recs)]
    filas = []
    for n, r in enumerate(recs, start=1):
        cx = r["__ctx"]
        f: dict = {"N° correlativo": n, "Archivo origen": r["__archivo"], "Hoja origen": r["__hoja"], "Fila en origen": r["__fila"]}
        for c in meta_pres:
            v = cx.get(c)
            if c in FECHAS:
                v = _a_fecha(v)
            elif c in ("Planilla Nº", "UE", "Programa", "Proyecto", "Actividad", "Fuente", "Organismo", "Entidad (código)"):
                v = _norm_codigo(v)
            f[c] = v
        for k in ident_keys:
            f[ident_out[k]] = r[k][0] if k in r else None
        mes = None
        if "mes" in r:
            mes = _mes_en_texto(str(r["mes"][0]), gestion, True)
        cat = norm_cat_prg(r["cat_prg"][0]) if "cat_prg" in r else None
        if cat is None and "prg" in r and "act" in r:
            cat = cat_prg_from_parts(r["prg"][0], r["pry"][0] if "pry" in r else 0, r["act"][0])
        if cat is None and cx.get("Programa") is not None and cx.get("Actividad") is not None:
            cat = cat_prg_from_parts(cx.get("Programa"), cx.get("Proyecto") or 0, cx.get("Actividad"))
        f["_cat"] = cat or r.get("__cat_ctx")
        f["_grupo"] = r.get("__grupo")
        for k in otros:
            f[nombre_col[k]] = r[k][0] if k in r else None
        f["_mes"] = mes or r["__mes_hoja"]
        filas.append(f)
    df = pd.DataFrame(filas)
    # ---- tipos
    texto = {ident_out[k] for k in ident_keys if k not in ("dias", "fnac")}
    for c in [nombre_col[k] for k in otros] + [ident_out[k] for k in ident_keys if k in ("dias", "fnac")]:
        s = df[c].dropna()
        if len(s) == 0 or c in texto:
            continue
        if s.map(lambda x: isinstance(x, (datetime, pd.Timestamp))).mean() >= 0.7:
            df[c] = pd.to_datetime(df[c], errors="coerce")
            continue
        tx = s.map(lambda x: isinstance(x, str) and re.fullmatch(r"\d{7,}", x.strip()) is not None).mean()
        nombre_ident = any(w in norm_key(c) for w in ("cuenta", "documento", "identificacion", "cedula", "nit", "telefono", "codigo"))
        if tx >= 0.7 or nombre_ident:
            df[c] = df[c].map(lambda v: None if v is None or (isinstance(v, float) and pd.isna(v)) else _norm_codigo(v)); continue
        if s.map(parse_amount).notna().mean() >= 0.7:
            df[c] = df[c].map(parse_amount)
        else:
            df[c] = df[c].map(lambda v: None if v is None or (isinstance(v, float) and pd.isna(v)) else (v if isinstance(v, str) else str(v)))
    for c in texto:
        df[c] = df[c].map(lambda v: None if v is None or (isinstance(v, float) and pd.isna(v)) else _norm_codigo(v))
    # ---- apertura programática con el Reporte 7 (y programas / fuentes / organismos importados)
    den = {}
    if r7 is not None and len(r7) and {"cat_prg", "desc_cat_prg"} <= set(r7.columns):
        den = {str(a): str(b) for a, b in zip(r7["cat_prg"], r7["desc_cat_prg"]) if pd.notna(a) and pd.notna(b)}

    def buscar(cat):
        if not cat:
            return None
        if cat in den:
            return den[cat]
        pr, ac = cat.split(".")[0], cat.split(".")[-1]
        c = [v for k, v in den.items() if k.split(".")[0] == pr and k.split(".")[-1] == ac]
        return c[0] if len(set(c)) == 1 else None
    cols_fin = ["N° correlativo", "Archivo origen", "Hoja origen", "Fila en origen"] + [c for c in meta_pres if c in META_COLS] + list(ident_out.values())
    tiene_cat = df["_cat"].notna().any()
    sin_den = 0
    est = [c for c in EST_COLS[:4] if c in meta_pres]
    cols_fin += est
    if tiene_cat:
        df["Cat. Programática (PRG.PRY.ACT)"] = df["_cat"]
        df["Apertura Programática (Reporte 7)"] = df["_cat"].map(buscar)
        cols_fin += ["Cat. Programática (PRG.PRY.ACT)", "Apertura Programática (Reporte 7)"]
        sin_den = int(((df["_cat"].notna()) & df["Apertura Programática (Reporte 7)"].isna()).sum())
        if programas:
            df["Denominación del Programa"] = df["_cat"].map(lambda c: programas.get(c.split(".")[0]) if c else None)
            cols_fin.append("Denominación del Programa")
        if not den:
            avisos.append("Se detectaron aperturas programáticas pero no se cargó el Reporte 7: no se agregó su denominación.")
        elif sin_den:
            faltan = sorted(set(df.loc[df["Apertura Programática (Reporte 7)"].isna() & df["_cat"].notna(), "_cat"]))
            avisos.append(f"{sin_den} fila(s) con apertura programática que no figura en el Reporte 7: {', '.join(faltan[:8])}{'…' if len(faltan) > 8 else ''}.")
    for c, cat_, nom in (("Fuente", fuentes, "Denominación Fuente"), ("Organismo", organismos, "Denominación Organismo")):
        if c in meta_pres:
            cols_fin.append(c)
            if cat_:
                df[nom] = df[c].map(lambda x: cat_.get(str(x)) if x is not None else None)
                cols_fin.append(nom)
    if "Organismo" in meta_pres and "Organismo" not in cols_fin:
        cols_fin.append("Organismo")
    if df["_grupo"].notna().any():
        df["Sección / Grupo (fila de grupo)"] = df["_grupo"]
        cols_fin.append("Sección / Grupo (fila de grupo)")
    cols_fin += [nombre_col[k] for k in otros if nombre_col[k] not in cols_fin]
    df[COL_MES] = df["_mes"].fillna("(sin mes)")
    cols_fin = list(dict.fromkeys(cols_fin))
    df = df[cols_fin + [COL_MES]].copy()
    sin_mes = int((df[COL_MES] == "(sin mes)").sum())
    if sin_mes:
        avisos.append(f"{sin_mes} fila(s) sin mes identificado: agregue el período o el mes en el título, la hoja o el nombre del archivo.")
    # ---- controles de coherencia
    k_ing = next((c for c in df.columns if "totalingresos" in norm_key(c)), None)
    k_des = next((c for c in df.columns if "totaldescuentos" in norm_key(c)), None)
    k_liq = next((c for c in df.columns if "liquido" in norm_key(c)), None)
    if k_ing and k_des and k_liq:
        ok3 = df[k_ing].notna() & df[k_des].notna() & df[k_liq].notna()
        d = (df[k_ing] - df[k_des] - df[k_liq]).abs()
        mal = df[ok3 & (d > 0.05)]
        if len(mal):
            avisos.append(f"{len(mal)} fila(s) donde Total Ingresos − Total Descuentos ≠ Líquido Pagable (p. ej. fila {int(mal.iloc[0]['Fila en origen'])} de {mal.iloc[0]['Archivo origen']}).")
    ci = "CI / Documento"
    if ci in df.columns:
        clave = [c for c in ("Planilla Nº", COL_MES) if c in df.columns]
        dup = df[df[ci].notna() & df.duplicated([ci] + clave, keep=False)]
        if len(dup):
            avisos.append(f"{dup[ci].nunique()} documento(s) aparecen más de una vez en la misma planilla y mes (revise: {', '.join(dup[ci].astype(str).unique()[:5])}).")
    for i in infos:
        if i["observacion"]:
            avisos.append(f"{i['archivo']} · {i['hoja']}: {i['observacion']}")
        if i["control"].startswith("⚠") or "⚠" in i["control"]:
            avisos.append(f"{i['archivo']} · {i['hoja']}: {i['control']}")
    meses = sorted(set(df[COL_MES]) - {"(sin mes)"}, key=_clave_mes)
    st = dict(archivos=len(arch), hojas_leidas=sum(1 for i in infos if i["filas"]), filas=len(df), meses=meses, columnas=len(df.columns),
              con_apertura=int(df["Cat. Programática (PRG.PRY.ACT)"].notna().sum()) if tiene_cat else 0, sin_denominacion=sin_den,
              numericas=[c for c in df.columns if pd.api.types.is_numeric_dtype(df[c]) and c not in ("N° correlativo", "Fila en origen")])
    return Resultado(df, pd.DataFrame(infos), avisos, st)


# --------------------------------------------------------------------------------------------- Excel
def exportar_excel(res: Resultado, path: str | Path) -> Path:
    """Tabla plana + resumen por mes y por planilla (con SUMIFS vivos) + resumen por archivo + avisos."""
    import numpy as np
    import xlsxwriter
    from xlsxwriter.utility import xl_col_to_name as cn
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    wb = xlsxwriter.Workbook(str(path), {"nan_inf_to_errors": True})
    b = {"font_name": "Calibri", "font_size": 10}
    fh = wb.add_format({**b, "bold": True, "bg_color": "#1F3864", "font_color": "#FFFFFF", "text_wrap": True, "valign": "vcenter", "align": "center", "border": 1})
    ft, fm_ = wb.add_format({**b, "num_format": "@"}), wb.add_format({**b, "num_format": "#,##0.00"})
    fi = wb.add_format({**b, "num_format": "0"})
    fd, fdt = wb.add_format({**b, "num_format": "dd/mm/yyyy"}), wb.add_format({**b, "num_format": "dd/mm/yyyy hh:mm"})
    fmes = wb.add_format({**b, "bold": True, "bg_color": "#E2EFDA"})
    ftot = wb.add_format({**b, "bold": True, "bg_color": "#D9E1F2", "top": 1, "num_format": "#,##0.00"})
    ftt = wb.add_format({**b, "bold": True, "bg_color": "#D9E1F2", "top": 1})
    df = res.df
    ws = wb.add_worksheet("Planillas normalizadas")
    ws.set_row(0, 34)
    num = set(res.stats.get("numericas", []))
    for j, c in enumerate(df.columns):
        ws.write_string(0, j, c, fh)
        ancho = 14
        if c in ("Nombre o Razón Social", "Apertura Programática (Reporte 7)", "Cargo", "Archivo origen", "Modalidad") or "Puesto" in c:
            ancho = 38
        elif c in ("Hoja origen", "Denominación del Programa", "Sección / Grupo (fila de grupo)", "Denominación Fuente", "Denominación Organismo"):
            ancho = 26
        elif c in FECHAS or c == COL_MES:
            ancho = 17
        ws.set_column(j, j, ancho)
    for j, c in enumerate(df.columns):
        for i, v in enumerate(df[c].tolist(), start=1):
            if v is None or (not isinstance(v, str) and pd.isna(v)):
                ws.write_blank(i, j, None, ft); continue
            if isinstance(v, (pd.Timestamp, datetime)):
                ws.write_datetime(i, j, pd.Timestamp(v).to_pydatetime(), fdt if (v.hour or v.minute) else fd)
            elif c in num:
                ws.write_number(i, j, float(v), fm_)
            elif c in ("N° correlativo", "Fila en origen"):
                ws.write_number(i, j, int(v), fi)
            else:
                ws.write_string(i, j, str(v), ft)
    ws.autofilter(0, 0, max(len(df), 1), len(df.columns) - 1)
    ws.freeze_panes(1, 0)
    n = len(df) + 1
    rng = lambda col: f"'Planillas normalizadas'!${cn(df.columns.get_loc(col))}$2:${cn(df.columns.get_loc(col))}${n}"   # noqa: E731
    pref = [c for c in df.columns if c in num and any(k in norm_key(c) for k in ("liquido", "totalingresos", "totalganado", "totaldescuentos", "haberbasico"))]
    sumcols = (pref + [c for c in df.columns if c in num and c not in pref and "dias" not in norm_key(c)])[:6]
    # --- resumen por mes
    ws2 = wb.add_worksheet("Resumen por mes")
    ws2.write_string(0, 0, "Resumen por mes de la planilla (fórmulas vivas sobre «Planillas normalizadas»)", wb.add_format({**b, "bold": True, "font_size": 12}))
    heads = ["Mes de la planilla", "Filas (registros)"] + sumcols
    ws2.set_row(2, 32)
    for j, h in enumerate(heads):
        ws2.write_string(2, j, h, fh); ws2.set_column(j, j, 20 if j else 22)
    meses = res.stats.get("meses", []) + (["(sin mes)"] if (df[COL_MES] == "(sin mes)").any() else [])
    for i, m in enumerate(meses, start=3):
        ws2.write_string(i, 0, m, fmes)
        sub = df[df[COL_MES] == m]
        ws2.write_formula(i, 1, f"=COUNTIF({rng(COL_MES)},A{i + 1})", fi, len(sub))
        for j, c in enumerate(sumcols, start=2):
            ws2.write_formula(i, j, f"=SUMIFS({rng(c)},{rng(COL_MES)},$A{i + 1})", fm_, float(sub[c].fillna(0).sum()))
    ft_ = 3 + len(meses)
    ws2.write_string(ft_, 0, "TOTAL", ftt)
    ws2.write_formula(ft_, 1, f"=SUM(B4:B{ft_})", ftot, len(df))
    for j, c in enumerate(sumcols, start=2):
        L = cn(j)
        ws2.write_formula(ft_, j, f"=SUM({L}4:{L}{ft_})", ftot, float(df[c].fillna(0).sum()))
    # --- resumen por planilla (mes, Nº de planilla, tipo, modalidad)
    if "Planilla Nº" in df.columns:
        ws5 = wb.add_worksheet("Resumen por planilla")
        gcols = [c for c in (COL_MES, "Planilla Nº", "Tipo de planilla", "Modalidad") if c in df.columns]
        heads = ["Mes", "Planilla Nº", "Tipo", "Modalidad"][:len(gcols)] + ["Filas"] + sumcols
        ws5.set_row(0, 32)
        for j, h in enumerate(heads):
            ws5.write_string(0, j, h, fh); ws5.set_column(j, j, 36 if h == "Modalidad" else 17)
        grp = df.groupby(gcols, dropna=False, sort=False)
        keys = sorted(grp.groups.keys(), key=lambda k: (_clave_mes(k[0] if isinstance(k, tuple) else k), str(k)))
        for i, k in enumerate(keys, start=1):
            k = k if isinstance(k, tuple) else (k,)
            conds, args = [], []
            for j, (c, kv) in enumerate(zip(gcols, k)):
                ws5.write_string(i, j, "" if kv is None or (not isinstance(kv, str) and pd.isna(kv)) else str(kv), ft)
                if kv is not None and not (not isinstance(kv, str) and pd.isna(kv)):
                    args += [rng(c), f"${cn(j)}{i + 1}"]
            sub = df
            for c, kv in zip(gcols, k):
                sub = sub[sub[c] == kv] if kv is not None and not (not isinstance(kv, str) and pd.isna(kv)) else sub[sub[c].isna()]
            ws5.write_formula(i, len(gcols), f"=COUNTIFS({','.join(args)})", fi, len(sub))
            for j, c in enumerate(sumcols, start=len(gcols) + 1):
                ws5.write_formula(i, j, f"=SUMIFS({rng(c)},{','.join(args)})", fm_, float(sub[c].fillna(0).sum()))
        ws5.freeze_panes(1, 0)
    # --- resumen por archivo
    ws3 = wb.add_worksheet("Resumen por archivo")
    heads = ["Archivo", "Hoja", "Planilla Nº", "Tipo", "Modalidad", "Período de pago", "Mes detectado", "Dónde se halló el mes", "Filas leídas", "Funcionarios (según el reporte)",
             "Control de totales", "Observación"]
    ws3.set_row(0, 30)
    for j, (h, w) in enumerate(zip(heads, (36, 18, 11, 14, 34, 24, 16, 20, 10, 14, 44, 50))):
        ws3.write_string(0, j, h, fh); ws3.set_column(j, j, w)
    for i, r in enumerate(res.resumen.to_dict("records"), start=1):
        for j, key in enumerate(("archivo", "hoja", "planilla", "tipo", "modalidad", "periodo", "mes", "fuente_mes", "filas", "funcionarios", "control", "observacion")):
            v = r.get(key)
            if v is None or (not isinstance(v, str) and pd.isna(v)):
                ws3.write_blank(i, j, None, ft)
            elif key in ("filas", "funcionarios"):
                ws3.write_number(i, j, int(v), fi)
            else:
                ws3.write_string(i, j, str(v), ft)
    ws3.freeze_panes(1, 0)
    if res.avisos:
        ws4 = wb.add_worksheet("Avisos")
        ws4.set_column(0, 0, 140); ws4.write_string(0, 0, "Avisos de la normalización", fh)
        for i, a in enumerate(res.avisos, start=1):
            ws4.write_string(i, 0, a, ft)
    wb.close()
    return path
