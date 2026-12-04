"""Reporte 8 · Cheques (Excel). Grupos: ACR (acreedores: partidas 13110, 13120, 13130…) y EGA (ejecución del gasto = comprobantes C-31).

Solo los registros EGA se relacionan con el gasto, mediante la clave C-31 (Nº Prev.Nº Com.Nº Dev.Nº Pag.Nº Sec.Nº SIP). De ellos se extrae:
Nº Cheque, Nº Recibo, Fecha Entregado, Fecha Conciliación y Estado del cheque. Los registros ACR se conservan en la tabla plana del R8.

El archivo puede traer el grupo como una COLUMNA o como FILAS-ENCABEZADO («ACR», «EGA») que preceden a sus registros: se aceptan ambas formas.
Las cabeceras se reconocen con el mismo motor de columnas (exacto → similitud) que el resto de los reportes."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import pandas as pd

from app.etl import excel_reader
from app.etl.columns import header_score, suggest_mapping, REPORT_FIELDS
from app.etl.keys import SEP
from app.utils.numfmt import clean_text, norm_key, parse_amount

GRUPOS = ("ACR", "EGA", "PLA")
COLS_R8 = ["grupo", "c31_original", "clave_c31", "partida", "nro_cheque", "nro_recibo", "beneficiario", "fecha_emision", "fecha_entregado",
           "fecha_conciliacion", "estado", "importe", "documento", "glosa", "nro_sigep", "nro_pago", "fecha_impreso", "fecha_anulado", "modalidad"]
_TOTAL_RE = re.compile(r"^\s*(sub\s*)?total(es)?\b", re.I)


def clave_desde_texto(v) -> str | None:
    """'EGA 113.1.1.1.0.0' | '113-1-1-1-0-0' | '113 1 1 1 0' -> '113.1.1.1.0.0' (6 partes; si trae 5 se agrega SIP=0)."""
    if v is None:
        return None
    nums = re.findall(r"\d+", str(v))
    if len(nums) == 5:
        nums.append("0")
    if len(nums) != 6:
        return None
    return SEP.join(str(int(n)) for n in nums)


def _grupo_de(v) -> str | None:
    if v is None:
        return None
    t = str(v).strip().upper()
    for g in GRUPOS:
        if t == g or t.startswith(g + " ") or t.startswith(g + "-") or t.startswith(g + ":"):
            return g
    return None


@dataclass
class R8Result:
    df: pd.DataFrame
    stats: dict = field(default_factory=dict)
    advertencias: list[str] = field(default_factory=list)
    headers: list = field(default_factory=list)
    mapping: object = None


# ---------------------------------------------------------------- formato nativo de SIGEP (RPagListadoCheques)
# Tres bloques en la misma hoja: ACR (Nro. Doc. Origen = Nº del acreedor), EGA (Nro. Doc. Origen = clave C-31) y PLA (planillas: sin C-31,
# se identifican por «Nro PAGO»). El archivo trae celdas combinadas con anchos distintos en cabecera y cuerpo, por lo que cada valor se asigna a
# la columna de cabecera más cercana (monto y estado se identifican por su posición al final de la fila).
_ETIQ = {"nrodocorigenacrega": "c31", "tipoplanilla": "tipo_planilla", "modalidad": "modalidad", "nroformulario": "nro_formulario", "tipodoc": "tipo_doc",
         "documento": "documento", "nombreorazonsocial": "beneficiario", "nrocheque": "nro_cheque", "nrorecibo": "nro_recibo", "nrosigep": "nro_sigep",
         "nropago": "nro_pago", "nrogrupo": "nro_grupo", "acr": "partida", "glosa": "glosa", "fechagenerado": "fecha_emision", "fechaimpreso": "fecha_impreso",
         "fechaentregado": "fecha_entregado", "fechaanuladoocancelad": "fecha_anulado", "fechaanuladoocancelado": "fecha_anulado",
         "fechaconciliacion": "fecha_conciliacion", "monto": "importe", "estado": "estado"}


def _hojas_anclas(path):
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=False, data_only=True)
    ws = wb.worksheets[0]
    rows = [list(r) for r in ws.iter_rows(values_only=True)]   # celdas combinadas: solo la celda ancla trae valor
    wb.close()
    return rows


def es_layout_sigep(path) -> bool:
    if str(path).lower().endswith(".xls"):
        return False
    try:
        rows = _hojas_anclas(path)[:60]
    except Exception:  # noqa: BLE001
        return False
    for r in rows:
        k = {norm_key(c) for c in r if isinstance(c, str)}
        if "nrocheque" in k and ("nrodocorigenacrega" in k or "tipoplanilla" in k):
            return True
    return False


def _parse_sigep(path) -> R8Result:
    rows = _hojas_anclas(path)
    header = None                                   # [(col, campo)]
    grupo = None
    recs, desc, leidas = [], 0, 0

    def es_cab(r):
        return any(isinstance(c, str) and norm_key(c) == "nrocheque" for c in r)

    for r in rows:
        cells = [(j, c) for j, c in enumerate(r) if c is not None and not (isinstance(c, str) and not c.strip())]
        if not cells:
            continue
        if es_cab(r):
            header = [(j, _ETIQ[norm_key(c)]) for j, c in cells if isinstance(c, str) and norm_key(c) in _ETIQ]
            continue
        txt = [str(c).strip().upper() for _, c in cells]
        if len(cells) == 1 and txt[0] in GRUPOS:
            grupo = txt[0]; continue
        if header is None or grupo is None or len(cells) < 6:
            desc += 1; continue                      # título, entidad, unidad…
        leidas += 1
        resto = {f: j for j, f in header}
        rec = {}
        # estado = última celda con texto; monto = número inmediatamente anterior
        j_est = cells[-1][0]
        if isinstance(cells[-1][1], str):
            rec["estado"] = cells[-1][1].strip().upper(); cells = cells[:-1]
        if cells and isinstance(cells[-1][1], (int, float)) and not isinstance(cells[-1][1], bool):
            rec["importe"] = float(cells[-1][1]); cells = cells[:-1]
        cand = [(j, f) for j, f in header if f not in ("estado", "importe")]
        for j, v in cells:
            f = min(cand, key=lambda t: (abs(t[0] - j), t[0]))[1]
            if f in rec and rec[f] is not None:      # dos valores en el mismo campo: conservar el primero
                continue
            rec[f] = v
        recs.append({"grupo": grupo, **rec})
    out = []
    for x in recs:
        g = x["grupo"]
        def t(k):
            v = x.get(k)
            if v is None:
                return None
            if isinstance(v, float) and v.is_integer():
                v = int(v)
            return str(v).strip() or None
        c31 = t("c31")
        out.append(dict(grupo=g, c31_original=c31, clave_c31=clave_desde_texto(c31) if g == "EGA" else None, partida=t("partida"), nro_cheque=t("nro_cheque"),
                        nro_recibo=t("nro_recibo"), beneficiario=t("beneficiario"), fecha_emision=x.get("fecha_emision"), fecha_entregado=x.get("fecha_entregado"),
                        fecha_conciliacion=x.get("fecha_conciliacion"), estado=x.get("estado"), importe=x.get("importe"), documento=t("documento"),
                        glosa=t("glosa"), nro_sigep=t("nro_sigep"), nro_pago=t("nro_pago"), fecha_impreso=x.get("fecha_impreso"),
                        fecha_anulado=x.get("fecha_anulado"), modalidad=" · ".join(a for a in (t("tipo_planilla"), t("modalidad")) if a) or None))
    df = pd.DataFrame(out, columns=COLS_R8)
    for c in ("fecha_emision", "fecha_impreso", "fecha_entregado", "fecha_anulado", "fecha_conciliacion"):
        df[c] = pd.to_datetime(df[c], errors="coerce")
    df["importe"] = pd.to_numeric(df["importe"], errors="coerce")
    n = lambda g: int((df["grupo"] == g).sum())      # noqa: E731
    st = dict(filas_leidas=leidas, filas_validas=len(df), descartadas=desc, ega=n("EGA"), acr=n("ACR"), pla=n("PLA"), columnas_renombradas=[], formato="SIGEP RPagListadoCheques")
    adv = []
    if len(df) and ((df["grupo"] == "EGA") & df["clave_c31"].isna()).any():
        adv.append(f"{int(((df['grupo'] == 'EGA') & df['clave_c31'].isna()).sum())} cheque(s) EGA sin C-31 de 6 partes reconocible.")
    return R8Result(df, st, adv, [], None)


def analizar(path, learned: dict | None = None, overrides: dict | None = None):
    raw = excel_reader.read_raw(path)
    hi, _ = excel_reader.find_header_row(raw.rows, "R8")
    if hi < 0:
        txt = [sum(isinstance(c, str) and c.strip() != "" for c in r) for r in raw.rows[:40]]
        hi = max(range(len(txt)), key=lambda i: txt[i]) if txt else 0
    headers = [clean_text(c) for c in raw.rows[hi]] if raw.rows else []
    return raw, hi, headers, suggest_mapping("R8", headers, learned, overrides)


def parse_r8_excel(path, learned: dict | None = None, overrides: dict | None = None) -> R8Result:
    if es_layout_sigep(path):
        return _parse_sigep(path)
    raw, hi, headers, mp = analizar(path, learned, overrides)
    faltan = mp.missing_required
    spec = {f.name: f for f in REPORT_FIELDS["R8"]}
    if faltan:
        raise ValueError("Reporte 8: faltan columnas obligatorias: " + ", ".join(spec[m].label for m in faltan))
    cidx = mp.col_index()
    adv: list[str] = []
    recs: list[dict] = []
    grupo_ctx = None
    leidas = descartadas = 0
    for ridx in range(hi + 1, len(raw.rows)):
        row = raw.rows[ridx]
        cells = [c for c in row if c is not None and not (isinstance(c, str) and not c.strip())]
        if not cells:
            continue
        leidas += 1
        txt = [str(c) for c in cells if isinstance(c, str)]
        if any(_TOTAL_RE.match(t) for t in txt[:3]):
            descartadas += 1
            continue
        g_cell = _grupo_de(row[cidx["grupo"]]) if "grupo" in cidx and cidx["grupo"] < len(row) else None
        # fila-encabezado de grupo: solo trae «ACR»/«EGA» (sin cheque ni importe)
        solo_grupo = len(cells) <= 2 and any(_grupo_de(c) for c in txt) and not any(isinstance(c, (int, float)) for c in cells)
        if solo_grupo:
            grupo_ctx = next(_grupo_de(c) for c in txt if _grupo_de(c))
            descartadas += 1
            continue
        if sum(norm_key(t) in {norm_key(h) for h in headers if h} for t in txt) >= 3:
            descartadas += 1                                  # cabecera repetida por salto de página
            continue
        rec = {}
        for name, i in cidx.items():
            v = row[i] if i < len(row) else None
            k = spec[name].kind
            if k == "num":
                rec[name] = parse_amount(v)
            elif k == "date":
                rec[name] = pd.to_datetime(v, dayfirst=True, errors="coerce") if v not in (None, "") else pd.NaT
            else:
                rec[name] = clean_text(v) if not isinstance(v, (int, float)) else (str(int(v)) if float(v).is_integer() else str(v))
        raw_c31 = rec.get("c31")
        grupo = g_cell or grupo_ctx or _grupo_de(raw_c31)
        clave = clave_desde_texto(raw_c31)
        if not rec.get("nro_cheque") and not clave:
            descartadas += 1                                  # fila sin cheque ni comprobante (título/nota)
            continue
        if grupo is None:                                     # sin grupo explícito: un C-31 de 6 partes es gasto (EGA)
            grupo = "EGA" if clave else "ACR"
        rec["grupo"] = grupo
        rec["clave_c31"] = clave if grupo == "EGA" else None
        rec["c31_original"] = raw_c31
        recs.append(rec)
    cols = COLS_R8
    df = pd.DataFrame(recs)
    for c in cols:
        if c not in df.columns:
            df[c] = None
    df = df[cols].copy()
    if len(df):
        df["importe"] = pd.to_numeric(df["importe"], errors="coerce")
        for c in ("fecha_emision", "fecha_entregado", "fecha_conciliacion"):
            df[c] = pd.to_datetime(df[c], errors="coerce")
        df["estado"] = df["estado"].map(lambda x: str(x).strip().upper() if x else None)
    st = dict(filas_leidas=leidas, filas_validas=len(df), descartadas=descartadas, ega=int((df["grupo"] == "EGA").sum()) if len(df) else 0,
              acr=int((df["grupo"] == "ACR").sum()) if len(df) else 0, pla=int((df["grupo"] == "PLA").sum()) if len(df) else 0, columnas_renombradas=mp.renamed())
    if len(df) and df["clave_c31"].isna().any() and (df["grupo"] == "EGA").any():
        n = int(((df["grupo"] == "EGA") & df["clave_c31"].isna()).sum())
        if n:
            adv.append(f"{n} cheque(s) del grupo EGA no traen un C-31 de 6 partes reconocible; no se pueden relacionar con el gasto.")
    return R8Result(df.reset_index(drop=True), st, adv, headers, mp)


def resumen_por_clave(r8: pd.DataFrame) -> pd.DataFrame:
    """Una fila por clave C-31 (EGA): cuando un C-31 tiene varios cheques se concatenan los números y se toman las fechas extremas."""
    x = r8[(r8["grupo"] == "EGA") & r8["clave_c31"].notna()]
    # un cheque ANULADO (y reemplazado) no es el cheque vigente del C-31: solo cuenta si no hay ninguno vigente
    vig = x[~x["estado"].fillna("").str.startswith("ANULADO")]
    x = pd.concat([vig, x[~x["clave_c31"].isin(vig["clave_c31"])]]) if len(vig) else x
    if x.empty:
        return pd.DataFrame(columns=["clave_c31", "ck_nro_cheque", "ck_nro_recibo", "ck_fecha_entregado", "ck_fecha_conciliacion", "ck_estado", "ck_cantidad"])

    def uni(s):
        v = [str(a) for a in dict.fromkeys(s.dropna()) if str(a).strip()]
        return " | ".join(v) if v else None
    g = x.groupby("clave_c31").agg(ck_nro_cheque=("nro_cheque", uni), ck_nro_recibo=("nro_recibo", uni), ck_fecha_entregado=("fecha_entregado", "max"),
                                   ck_fecha_conciliacion=("fecha_conciliacion", "max"), ck_estado=("estado", uni), ck_cantidad=("nro_cheque", "count")).reset_index()
    return g
