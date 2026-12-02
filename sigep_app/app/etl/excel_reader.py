"""Lectura y saneamiento de reportes SIGEP en Excel con estructura tabular (Reportes 1 y 7).

Limpieza estructural automática:
  * descombina celdas (unmerge) y replica el valor de la celda combinada;
  * detecta la fila de cabeceras (ignora títulos institucionales superiores);
  * elimina cabeceras repetidas por salto de página, filas vacías, subtotales/totales y filas sin clave;
  * rellena hacia abajo (forward-fill) las columnas de dimensión en blanco.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from app.etl.columns import (REPORT_FIELDS, MappingResult, header_score, suggest_mapping)
from app.etl.keys import norm_cat_prg
from app.utils.numfmt import clean_text, norm_key, parse_amount

DIM_FFILL = ("entidad", "da", "ue", "cat_prg", "fte", "org")
_TOTAL_RE = re.compile(r"^\s*(sub\s*)?total(es)?\b", re.I)


@dataclass
class LoadStats:
    report: str
    archivo: str = ""
    hoja: str = ""
    fila_cabecera: int = 0
    filas_leidas: int = 0
    filas_validas: int = 0
    descartadas: dict[str, int] = field(default_factory=dict)
    celdas_descombinadas: int = 0
    columnas_renombradas: list[tuple[str, str]] = field(default_factory=list)
    advertencias: list[str] = field(default_factory=list)

    @property
    def filas_descartadas(self) -> int:
        return sum(self.descartadas.values())

    def drop(self, why: str, n: int = 1):
        self.descartadas[why] = self.descartadas.get(why, 0) + n


@dataclass
class RawSheet:
    rows: list[list]            # matriz ya descombinada
    sheet: str
    merged: int


def read_raw(path: str | Path, sheet: str | None = None) -> RawSheet:
    """Carga la hoja completa como matriz, descombinando celdas combinadas (.xlsx/.xlsm/.xls)."""
    path = Path(path)
    ext = path.suffix.lower()
    if ext in (".xlsx", ".xlsm"):
        import openpyxl
        wb = openpyxl.load_workbook(path, data_only=True)
        ws = wb[sheet] if sheet else wb.worksheets[0]
        merged = list(ws.merged_cells.ranges)
        # openpyxl devuelve None en las celdas no ancla: replicamos el valor del ancla en todo el rango
        fills = {}
        for rng in merged:
            v = ws.cell(rng.min_row, rng.min_col).value
            for r in range(rng.min_row, rng.max_row + 1):
                for c in range(rng.min_col, rng.max_col + 1):
                    fills[(r, c)] = v
        rows = []
        for r_idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
            row = list(row)
            if fills:
                for c_idx in range(len(row)):
                    k = (r_idx, c_idx + 1)
                    if k in fills:
                        row[c_idx] = fills[k]
            rows.append(row)
        return RawSheet(rows, ws.title, len(merged))
    if ext == ".xls":
        df = pd.read_excel(path, sheet_name=sheet or 0, header=None, engine="xlrd")
        df = df.where(pd.notna(df), None)
        return RawSheet(df.values.tolist(), str(sheet or 0), 0)
    raise ValueError(f"Formato no soportado: {ext}")


def find_header_row(rows: list[list], report: str, scan: int = 40) -> tuple[int, int]:
    """Devuelve (índice_fila, puntaje) de la fila con más cabeceras reconocibles."""
    best, best_i = 0, -1
    for i, row in enumerate(rows[:scan]):
        sc = header_score(report, row)
        if sc > best:
            best, best_i = sc, i
    return best_i, best


@dataclass
class Analysis:
    report: str
    path: str
    sheet: str
    header_row: int
    headers: list[str | None]
    mapping: MappingResult
    raw: RawSheet


def analyze(path, report: str, learned: dict[str, str] | None = None, overrides=None,
            raw: RawSheet | None = None) -> Analysis:
    """Paso previo de validación de columnas: detecta cabeceras y sugiere el emparejamiento."""
    raw = raw or read_raw(path)
    hi, score = find_header_row(raw.rows, report)
    if hi < 0:
        # sin coincidencias exactas: usar la fila con más celdas de texto como candidata
        txt = [sum(isinstance(c, str) and c.strip() != "" for c in r) for r in raw.rows[:40]]
        hi = max(range(len(txt)), key=lambda i: txt[i]) if txt else 0
    headers = [clean_text(c) for c in raw.rows[hi]] if raw.rows else []
    mapping = suggest_mapping(report, headers, learned, overrides)
    return Analysis(report, str(path), raw.sheet, hi, headers, mapping, raw)


def load_table(an: Analysis) -> tuple[pd.DataFrame, LoadStats]:
    """Aplica el mapeo confirmado y devuelve la tabla limpia con tipos estrictos."""
    spec = {f.name: f for f in REPORT_FIELDS[an.report]}
    cidx = an.mapping.col_index()
    st = LoadStats(an.report, Path(an.path).name, an.sheet, an.header_row + 1)
    st.celdas_descombinadas = an.raw.merged
    st.columnas_renombradas = an.mapping.renamed()
    miss = an.mapping.missing_required
    if miss:
        raise ValueError("Faltan columnas obligatorias: " + ", ".join(spec[m].label for m in miss))

    header_keys = {norm_key(h) for h in an.headers if h}
    recs: list[dict] = []
    for ridx in range(an.header_row + 1, len(an.raw.rows)):
        row = an.raw.rows[ridx]
        if all(c is None or (isinstance(c, str) and not c.strip()) for c in row):
            continue                                   # fila en blanco (no cuenta como leída)
        st.filas_leidas += 1
        txt_cells = [str(c) for c in row if isinstance(c, str) and c.strip()]
        # cabecera repetida por salto de página
        if sum(norm_key(c) in header_keys for c in txt_cells) >= max(3, len(txt_cells) // 2 + 1) and len(txt_cells) >= 3:
            st.drop("cabecera repetida"); continue
        # subtotales / totales intermedios
        if any(_TOTAL_RE.match(c) for c in txt_cells[:4]):
            st.drop("subtotal/total"); continue
        rec = {}
        for name, i in cidx.items():
            v = row[i] if i < len(row) else None
            kind = spec[name].kind
            if kind == "num":
                rec[name] = parse_amount(v)
            elif kind == "date":
                rec[name] = pd.to_datetime(v, dayfirst=True, errors="coerce") if v not in (None, "") else pd.NaT
            else:
                rec[name] = clean_text(v) if not isinstance(v, (int, float)) else (str(int(v)) if float(v).is_integer() else str(v))
        recs.append(rec)

    df = pd.DataFrame(recs, columns=list(cidx.keys()))
    if df.empty:
        st.advertencias.append("No se encontraron filas de datos tras la cabecera.")
        return df, st

    amount_cols = [c for c in df.columns if spec[c].kind == "num"]
    # forward-fill de dimensiones solo en filas que traen importes
    has_amt = df[amount_cols].notna().any(axis=1) if amount_cols else pd.Series(True, index=df.index)
    for c in DIM_FFILL:
        if c in df.columns:
            filled = df[c].where(df[c].notna() & (df[c] != ""), None).ffill()
            df[c] = df[c].where(df[c].notna() & (df[c] != ""), filled.where(has_amt))
    # filas sin clave (títulos, notas al pie)
    key_cols = ["cat_prg"] + (["objeto"] if an.report == "R1" else [])
    bad = df[key_cols].isna().any(axis=1) | (df[key_cols] == "").any(axis=1)
    if bad.any():
        st.drop("fila sin clave (título/nota)", int(bad.sum()))
    df = df[~bad].copy()

    df["cat_prg_raw"] = df["cat_prg"]
    df["cat_prg"] = df["cat_prg_raw"].map(norm_cat_prg)
    nocat = df["cat_prg"].isna()
    if nocat.any():
        st.drop("categoría programática inválida", int(nocat.sum()))
        df = df[~nocat].copy()
    for c in amount_cols:
        df[c] = df[c].fillna(0.0).astype(float)
    # derivados si el reporte no los trae
    if an.report == "R1":
        if "saldo_devengar" not in df.columns and {"pres_vigente", "devengado"} <= set(df.columns):
            df["saldo_devengar"] = df["pres_vigente"] - df["devengado"]
        for c in ("fte", "org", "objeto"):
            df[c] = df[c].astype(str).str.strip()
        df["grupo"] = df["objeto"].str[:1]
    df = df.reset_index(drop=True)
    st.filas_validas = len(df)
    return df, st
