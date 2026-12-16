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
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from app.etl.keys import cat_prg_from_parts, norm_cat_prg
from app.utils.numfmt import clean_text, norm_key, parse_amount

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
_ABREV = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6, "jul": 7, "ago": 8, "sep": 9, "set": 9, "oct": 10, "nov": 11, "dic": 12}
_MES_LARGO = {m: i + 1 for i, m in enumerate(MESES)} | {"setiembre": 9}

COL_MES = "Mes de la planilla"
IDENT = {                                   # campo -> (encabezado de salida, sinónimos normalizados con norm_key)
    "nro": ("N° en la planilla", {"n", "nro", "no", "num", "numero", "correlativo", "nrocorrelativo", "norden", "nroorden", "orden"}),
    "ci": ("CI / Documento", {"ci", "cedula", "cedulaidentidad", "ceduladeidentidad", "ceduladeidentidadci", "cideidentidad", "nrodeci", "documento", "ndocumento", "nrodocumento", "cinit",
                                "carnet", "carnetidentidad", "nrocedula", "ndecedula", "cedulaidentidad"}),
    "nombre": ("Nombre o Razón Social", {"nombre", "nombres", "nombrecompleto", "nombreyapellido", "nombresyapellidos", "apellidosynombres", "apellidosnombres",
                                         "apellidoynombre", "apellidonombre", "nombreorazonsocial", "funcionario", "empleado", "trabajador", "personal",
                                         "nombredelfuncionario", "nombredeltrabajador", "nombreyapellidos", "apellidoypaterno"}),
    "cargo": ("Cargo", {"cargo", "cargofuncion", "denominaciondelcargo", "denominacioncargo", "puesto", "cargodesempenado", "cargoquedesempena"}),
    "item": ("Ítem", {"item", "nroitem", "nitem", "codigoitem", "itemcargo", "noitem", "numeroitem"}),
    "cat_prg": ("Categoría Programática (origen)", {"categoriaprogramatica", "catprg", "catprog", "categoriaprog", "aperturaprogramatica", "estructuraprogramatica",
                                                    "programatica", "categoria", "apertura", "catprgpryact", "prgpryact", "cat"}),
    "prg": ("Programa", {"prg", "programa", "cod programa", "codprograma"}),
    "pry": ("Proyecto", {"pry", "proyecto", "codproyecto"}),
    "act": ("Actividad", {"act", "actividad", "codactividad"}),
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


# --------------------------------------------------------------------------------------------- utilidades
def _natural(p: Path):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", p.name)]


def _es_texto(c) -> bool:
    return isinstance(c, str) and c.strip() != "" and parse_amount(c) is None


def _llenas(row) -> list:
    return [c for c in row if c is not None and not (isinstance(c, str) and not c.strip())]


def _cargar_hojas(path: Path):
    """Itera (nombre_hoja, matriz) de cada hoja visible; celdas combinadas replicadas en todo su rango (como read_raw)."""
    if path.suffix.lower() in (".xlsx", ".xlsm"):
        import openpyxl
        wb = openpyxl.load_workbook(path, data_only=True)
        for ws in wb.worksheets:
            if ws.sheet_state != "visible":
                continue
            fills = {}
            for rng in ws.merged_cells.ranges:
                v = ws.cell(rng.min_row, rng.min_col).value
                for r in range(rng.min_row, rng.max_row + 1):
                    for c in range(rng.min_col, rng.max_col + 1):
                        fills[(r, c)] = v
            rows = []
            for ri, row in enumerate(ws.iter_rows(values_only=True), start=1):
                row = list(row)
                if fills:
                    for ci in range(len(row)):
                        k = (ri, ci + 1)
                        if k in fills:
                            row[ci] = fills[k]
                rows.append(row)
            yield ws.title, rows
        wb.close()
    else:
        for name, df in pd.read_excel(path, sheet_name=None, header=None, engine="xlrd").items():
            df = df.where(pd.notna(df), None)
            yield str(name), df.values.tolist()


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


# --------------------------------------------------------------------------------------------- cabecera
def _puntaje_cab(row) -> int:
    cells = _llenas(row)
    textos = [c for c in cells if _es_texto(c)]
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


def _nombres_columnas(rows, hi: int) -> tuple[list[str | None], int]:
    """Nombres de columna (combina cabecera de 2 filas: «grupo» + «subtítulo») y el índice de la primera fila de datos."""
    top = [clean_text(c) for c in rows[hi]]
    nxt = rows[hi + 1] if hi + 1 < len(rows) else []
    n_nxt = _llenas(nxt)
    dos = (len(n_nxt) >= 2 and sum(_es_texto(c) for c in n_nxt) >= 0.7 * len(n_nxt)
           and not any(isinstance(c, (int, float)) and not isinstance(c, bool) for c in n_nxt))
    if not dos:
        return top, hi + 1
    sub = [clean_text(c) for c in nxt] + [None] * (len(top) - len(nxt))
    # el padre de una cabecera combinada («Haberes» sobre «Haber Básico») se replica hacia la derecha para poder desambiguar
    padre, ult = [], None
    for t in top:
        ult = t or ult
        padre.append(ult)
    hijo = [(sub[j] if j < len(sub) else None) or top[j] for j in range(len(top))]
    cnt: dict[str, int] = {}
    for h in hijo:
        if h:
            cnt[norm_key(h)] = cnt.get(norm_key(h), 0) + 1
    out = []
    for j, h in enumerate(hijo):
        if h and cnt[norm_key(h)] > 1 and padre[j] and norm_key(padre[j]) != norm_key(h):
            out.append(f"{padre[j]} {h}")          # nombre repetido en grupos distintos: «Descuentos Otros»
        else:
            out.append(h)
    return out, hi + 2


def _campo_ident(nombre: str | None) -> str | None:
    k = norm_key(nombre)
    if not k:
        return None
    for campo, sinonimos in _SIN.items():
        if k in {norm_key(s) for s in sinonimos}:
            return campo
    return None


# --------------------------------------------------------------------------------------------- una hoja
def _leer_hoja(rows, archivo: str, hoja: str, gestion: int, avisos: list[str]) -> tuple[list[dict], dict]:
    hi = _fila_cabecera(rows)
    info = dict(archivo=archivo, hoja=hoja, filas=0, mes=None, fuente_mes=None, observacion="")
    if hi < 0:
        info["observacion"] = "no se reconoció una cabecera de planilla (hoja omitida)"
        return [], info
    nombres, d0 = _nombres_columnas(rows, hi)
    # mes de la hoja: título, nombre de hoja, nombre de archivo
    titulo = " ".join(str(c) for r in rows[:hi] for c in _llenas(r) if isinstance(c, str))
    mes_hoja = fuente = None
    for txt, ab, f in ((titulo, False, "título de la hoja"), (hoja, True, "nombre de la hoja"), (Path(archivo).stem, True, "nombre del archivo")):
        mes_hoja = _mes_en_texto(txt, gestion, ab)
        if mes_hoja:
            fuente = f; break
    if not mes_hoja:                                   # texto con mes en cualquier celda cercana (ej. debajo de la cabecera)
        for r in rows[:hi + 3]:
            for c in _llenas(r):
                if isinstance(c, str) and (mm := _mes_en_texto(c, gestion)):
                    mes_hoja, fuente = mm, "texto de la hoja"; break
            if mes_hoja:
                break
    info["mes"], info["fuente_mes"] = mes_hoja, fuente
    # categoría programática en el título (ej. «APERTURA PROGRAMÁTICA: 000.0.001»)
    cat_ctx = None
    for r in rows[:hi]:
        for c in _llenas(r):
            if isinstance(c, str) and (m := _CAT_TXT.search(c)):
                cat_ctx = norm_cat_prg(".".join(m.groups())) or cat_ctx
    claves, vistos = [], {}                      # por columna: (clave, nombre mostrado) o None
    for j, n in enumerate(nombres):
        if not n:
            claves.append(None); continue
        campo = _campo_ident(n)
        k = campo or norm_key(n) or f"col{j}"
        vistos[k] = vistos.get(k, 0) + 1
        if vistos[k] > 1:                                  # encabezado repetido en la misma hoja
            claves.append((f"{k}__{vistos[k]}", f"{n} ({vistos[k]})"))
        else:
            claves.append((k, n))
    hdr_keys = {norm_key(n) for n in nombres if n}
    out: list[dict] = []
    grupo = None
    for ri in range(d0, len(rows)):
        row = rows[ri]
        cells = _llenas(row)
        if not cells:
            continue
        txt = [str(c) for c in cells if isinstance(c, str)]
        if any(_TOTAL_RE.match(t) for t in txt[:3]):
            continue
        if sum(norm_key(t) in hdr_keys for t in txt) >= 3:            # cabecera repetida por salto de página
            continue
        if len(cells) <= 2:                                            # fila de título / grupo / apertura
            t = " ".join(txt)
            m = _CAT_TXT.search(t)
            if m and (cc := norm_cat_prg(".".join(m.groups()))):
                cat_ctx = cc
            elif txt and not any(isinstance(c, (int, float)) for c in cells):
                grupo = clean_text(t)
            continue
        if len(cells) < 3 or not any(isinstance(c, str) for c in cells) or not any(parse_amount(c) is not None for c in cells):
            continue
        rec: dict = {"__fila": ri + 1}
        for j, kc in enumerate(claves):
            if kc is None or j >= len(row):
                continue
            v = row[j]
            if v is None or (isinstance(v, str) and not v.strip()):
                continue
            rec[kc[0]] = (clean_text(v) if isinstance(v, str) else v, kc[1])
        rec["__cat_ctx"] = cat_ctx
        rec["__grupo"] = grupo
        rec["__mes_hoja"] = mes_hoja
        out.append(rec)
    info["filas"] = len(out)
    if not out:
        info["observacion"] = "sin filas de datos"
    elif not mes_hoja:
        info["observacion"] = "no se encontró el mes (revise título, hoja o archivo)"
    return out, info


# --------------------------------------------------------------------------------------------- consolidación
def consolidar_carpeta(carpeta: str | Path, r7: pd.DataFrame | None = None, programas: dict | None = None, gestion: int | None = None,
                       recursivo: bool = False, log=lambda s: None) -> Resultado:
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
                r, info = _leer_hoja(rows, p.name, hoja, gestion, avisos)
                infos.append(info)
                for x in r:
                    x["__archivo"], x["__hoja"] = p.name, hoja
                recs.extend(r)
                log(f"  {p.name} · «{hoja}»: {info['filas']} filas · {info['mes'] or 'sin mes'}" + (f" ({info['fuente_mes']})" if info['fuente_mes'] else "")
                    + (f" · ⚠ {info['observacion']}" if info["observacion"] else ""))
        except Exception as e:  # noqa: BLE001
            infos.append(dict(archivo=p.name, hoja="—", filas=0, mes=None, fuente_mes=None, observacion=f"no se pudo leer: {e}"))
            avisos.append(f"{p.name}: no se pudo leer ({e})")
    if not recs:
        raise ValueError("No se encontró ninguna fila de planilla. Verifique que los archivos tengan cabeceras como Nombre, Cargo, Haber básico, Líquido pagable…")
    # ---- columnas: identidad + resto en orden de aparición
    nombre_col: dict[str, str] = {}
    orden: list[str] = []
    for r in recs:
        for k, v in r.items():
            if k.startswith("__"):
                continue
            if k not in nombre_col:
                nombre_col[k] = v[1]; orden.append(k)
    ident_keys = [k for k in IDENT if k in nombre_col]
    ident_out = {k: IDENT[k][0] for k in ident_keys}
    otros = [k for k in orden if k not in IDENT and "__" not in k.replace("__fila", "")] + [k for k in orden if "__" in k and k not in IDENT]
    otros = list(dict.fromkeys(otros))
    filas = []
    for n, r in enumerate(recs, start=1):
        f: dict = {"N° correlativo": n, "Archivo origen": r["__archivo"], "Hoja origen": r["__hoja"], "Fila en origen": r["__fila"]}
        for k in ident_keys:
            f[ident_out[k]] = r[k][0] if k in r else None
        # mes por fila (columna «Mes») o de la hoja
        mes = None
        if "mes" in r:
            mes = _mes_en_texto(r["mes"][0], gestion, True) or _mes_en_texto(str(r["mes"][0]), gestion, True)
        # apertura programática: columna de categoría, o Programa/Proyecto/Actividad, o la fila-grupo/título
        cat = None
        if "cat_prg" in r:
            cat = norm_cat_prg(r["cat_prg"][0])
        if cat is None and "prg" in r and "act" in r:
            cat = cat_prg_from_parts(r["prg"][0], r["pry"][0] if "pry" in r else 0, r["act"][0])
        if cat is None:
            cat = r.get("__cat_ctx")
        f["_cat"] = cat
        f["_grupo"] = r.get("__grupo")
        for k in otros:
            f[nombre_col[k]] = r[k][0] if k in r else None
        f["_mes"] = mes or r["__mes_hoja"]
        filas.append(f)
    df = pd.DataFrame(filas)
    # ---- tipos: columnas numéricas (≥70 % de sus valores son importes); las de identidad quedan como texto
    texto = {ident_out.get(k) for k in ident_keys}
    for c in [nombre_col[k] for k in otros]:
        s = df[c].dropna()
        if len(s) == 0 or c in texto:
            continue
        num = s.map(parse_amount)
        if num.notna().mean() >= 0.7:
            df[c] = df[c].map(parse_amount)
        else:
            df[c] = df[c].map(lambda v: None if v is None or (isinstance(v, float) and pd.isna(v)) else (v if isinstance(v, str) else str(v)))
    for c in ident_out.values():
        df[c] = df[c].map(lambda v: None if v is None or (isinstance(v, float) and pd.isna(v)) else (str(int(v)) if isinstance(v, float) and float(v).is_integer() else str(v)))
    # ---- apertura programática con el Reporte 7 (y programas importados)
    den, sin_den = {}, 0
    if r7 is not None and len(r7) and {"cat_prg", "desc_cat_prg"} <= set(r7.columns):
        den = {str(a): str(b) for a, b in zip(r7["cat_prg"], r7["desc_cat_prg"]) if pd.notna(a) and pd.notna(b)}

    def buscar(cat):
        if not cat:
            return None
        if cat in den:
            return den[cat]
        pr, _, ac = cat.split(".")[0], None, cat.split(".")[-1]
        c = [v for k, v in den.items() if k.split(".")[0] == pr and k.split(".")[-1] == ac]
        return c[0] if len(set(c)) == 1 else None                       # sin proyecto coincidente: solo si es única
    tiene_cat = df["_cat"].notna().any()
    cols_fin = ["N° correlativo", "Archivo origen", "Hoja origen", "Fila en origen"] + list(ident_out.values())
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
    if df["_grupo"].notna().any():
        df["Sección / Grupo (fila de grupo)"] = df["_grupo"]
        cols_fin.append("Sección / Grupo (fila de grupo)")
    cols_fin += [nombre_col[k] for k in otros if nombre_col[k] not in cols_fin]
    df[COL_MES] = df["_mes"].fillna("(sin mes)")
    df = df[cols_fin + [COL_MES]].copy()
    sin_mes = int((df[COL_MES] == "(sin mes)").sum())
    if sin_mes:
        avisos.append(f"{sin_mes} fila(s) sin mes identificado: agregue el mes en el título, la hoja o el nombre del archivo.")
    for i in infos:
        if i["observacion"]:
            avisos.append(f"{i['archivo']} · {i['hoja']}: {i['observacion']}")
    meses = sorted(set(df[COL_MES]) - {"(sin mes)"}, key=_clave_mes)
    st = dict(archivos=len(arch), hojas_leidas=sum(1 for i in infos if i["filas"]), filas=len(df), meses=meses, columnas=len(df.columns),
              con_apertura=int(df["Cat. Programática (PRG.PRY.ACT)"].notna().sum()) if tiene_cat else 0, sin_denominacion=sin_den,
              numericas=[c for c in df.columns if pd.api.types.is_numeric_dtype(df[c]) and c not in ("N° correlativo", "Fila en origen")])
    return Resultado(df, pd.DataFrame(infos), avisos, st)


# --------------------------------------------------------------------------------------------- Excel
def exportar_excel(res: Resultado, path: str | Path) -> Path:
    """Tabla plana + resumen por archivo + resumen por mes (con SUMIFS vivos) + avisos."""
    import numpy as np
    import xlsxwriter
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    wb = xlsxwriter.Workbook(str(path), {"nan_inf_to_errors": True})
    b = {"font_name": "Calibri", "font_size": 10}
    fh = wb.add_format({**b, "bold": True, "bg_color": "#1F3864", "font_color": "#FFFFFF", "text_wrap": True, "valign": "vcenter", "align": "center", "border": 1})
    ft, fm_ = wb.add_format({**b, "num_format": "@"}), wb.add_format({**b, "num_format": "#,##0.00"})
    fi = wb.add_format({**b, "num_format": "0"})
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
        if c in ("Nombre o Razón Social", "Apertura Programática (Reporte 7)", "Cargo", "Archivo origen"):
            ancho = 38
        elif c in ("Hoja origen", "Denominación del Programa", "Sección / Grupo (fila de grupo)"):
            ancho = 26
        ws.set_column(j, j, ancho)
    for j, c in enumerate(df.columns):
        vals = df[c].tolist()
        for i, v in enumerate(vals, start=1):
            if v is None or (isinstance(v, float) and np.isnan(v)):
                ws.write_blank(i, j, None, ft); continue
            if c in num:
                ws.write_number(i, j, float(v), fm_)
            elif c in ("N° correlativo", "Fila en origen"):
                ws.write_number(i, j, int(v), fi)
            else:
                ws.write_string(i, j, str(v), ft)
    ws.autofilter(0, 0, max(len(df), 1), len(df.columns) - 1)
    ws.freeze_panes(1, 0)
    # --- resumen por mes
    ws2 = wb.add_worksheet("Resumen por mes")
    ws2.write_string(0, 0, "Resumen por mes de la planilla (fórmulas vivas sobre «Planillas normalizadas»)", wb.add_format({**b, "bold": True, "font_size": 12}))
    cm = xlsxwriter.utility.xl_col_to_name(df.columns.get_loc(COL_MES))
    pref = [c for c in df.columns if c in num and any(k in norm_key(c) for k in ("liquido", "totalganado", "totalhaber", "totaldescuento", "haberbasico"))]
    sumcols = (pref + [c for c in df.columns if c in num and c not in pref])[:6]
    heads = ["Mes de la planilla", "Filas (registros)"] + sumcols
    ws2.set_row(2, 32)
    for j, h in enumerate(heads):
        ws2.write_string(2, j, h, fh); ws2.set_column(j, j, 20 if j else 22)
    meses = res.stats.get("meses", []) + (["(sin mes)"] if (df[COL_MES] == "(sin mes)").any() else [])
    n = len(df) + 1
    rng = lambda col: f"'Planillas normalizadas'!${xlsxwriter.utility.xl_col_to_name(df.columns.get_loc(col))}$2:${xlsxwriter.utility.xl_col_to_name(df.columns.get_loc(col))}${n}"   # noqa: E731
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
        L = xlsxwriter.utility.xl_col_to_name(j)
        ws2.write_formula(ft_, j, f"=SUM({L}4:{L}{ft_})", ftot, float(df[c].fillna(0).sum()))
    # --- resumen por archivo
    ws3 = wb.add_worksheet("Resumen por archivo")
    heads = ["Archivo", "Hoja", "Filas leídas", "Mes detectado", "Dónde se halló el mes", "Observación"]
    ws3.set_row(0, 30)
    for j, (h, w) in enumerate(zip(heads, (40, 24, 12, 18, 22, 60))):
        ws3.write_string(0, j, h, fh); ws3.set_column(j, j, w)
    for i, r in enumerate(res.resumen.itertuples(index=False), start=1):
        for j, v in enumerate((r.archivo, r.hoja, r.filas, r.mes, r.fuente_mes, r.observacion)):
            if v is None or (isinstance(v, float) and np.isnan(v)):
                ws3.write_blank(i, j, None, ft)
            elif j == 2:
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
