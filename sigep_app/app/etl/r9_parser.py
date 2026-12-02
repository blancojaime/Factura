"""Parser del Reporte 9 (Ejecución de Gastos Prev-Com-Dev-Pag) exportado de SIGEP a Excel.

El reporte NO es una tabla: es una secuencia jerárquica repetida por documento (C-31):

    [fila de etiquetas del documento]   Tipo | Ent. | DA | Nº Prev. | Nº | Nº | Nº | Sec. | C. | ... | Estado
    [fila de datos del documento]
      [etiquetas de bloque]             Fte. | Org. | Banco | Cuenta | Libreta
      [datos del bloque]
        [etiquetas de detalle]          UE | Prog. | Proy. | Act. | Obj. | Ent. Trans. | Imp. Prev | Com | Dev | Pago
        [N filas de detalle]
        Total:                          (subtotal del bloque -> se elimina)
      ... (más bloques)
    Total Documento:                    (se usa para auditar la suma del detalle)
    Resumen: <glosa>
    ...
    Total                               (total general del reporte -> control)

Se aplana a: tabla de documentos (1 fila por C-31) y tabla de detalle (1 fila por línea de gasto),
usando el mismo motor de alias que los demás reportes para tolerar cambios de nombre de cabeceras.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from app.etl.columns import MappingResult, suggest_mapping
from app.etl.keys import cat_prg_from_parts, clave_c31
from app.utils.numfmt import clean_text, norm_key, parse_amount

DOC_KEYS = {"tipo", "ent", "da", "nprev", "n", "sec", "c", "sisin", "sigade", "sist", "tipodoc", "ndoc", "nde",
            "fechadeaprobacion", "fechadefirma", "totalautorizado", "deducciones", "multas", "liquidopagable", "estado"}
BLOQUE_KEYS = {"fte", "org", "banco", "cuenta", "libreta"}
DET_KEYS = {"ue", "prog", "proy", "act", "obj", "enttrans", "importepreventivo", "importecompromiso",
            "importedevengado", "importepago"}


@dataclass
class R9Result:
    docs: pd.DataFrame
    detalle: pd.DataFrame
    stats: dict = field(default_factory=dict)
    mappings: dict[str, MappingResult] = field(default_factory=dict)
    advertencias: list[str] = field(default_factory=list)

    @property
    def needs_review(self) -> bool:
        return any(m.needs_review for m in self.mappings.values())


def _labels(row) -> list[tuple[int, str]]:
    return [(j, str(v).strip()) for j, v in enumerate(row) if v is not None and str(v).strip() != ""]


def _kind(row) -> str:
    """Clasifica la fila: doc_labels | bloque_labels | det_labels | other."""
    keys = {norm_key(v) for _, v in _labels(row) if isinstance(v, str)}
    if len(keys & DOC_KEYS) >= 6 and "nprev" in keys | {"nprev"} & keys:
        return "doc_labels"
    if len(keys & BLOQUE_KEYS) >= 4:
        return "bloque_labels"
    if len(keys & DET_KEYS) >= 5:
        return "det_labels"
    return "other"


class _ColMap:
    """Mapa columna_excel -> campo canónico, a partir de la fila de etiquetas (con alias y posición)."""

    def __init__(self, report: str, row, learned, overrides):
        pairs = _labels(row)
        self.cols = [j for j, _ in pairs]
        headers = [t for _, t in pairs]
        self.mapping = suggest_mapping(report, headers, learned, overrides)
        self.by_col: dict[int, str] = {}
        for it in self.mapping.items.values():
            if it.index is not None:
                self.by_col[self.cols[it.index]] = it.field

    def assign(self, row) -> dict[str, object]:
        """Asigna cada valor de la fila de datos a la etiqueta más cercana (tolera desfases por celdas combinadas)."""
        out: dict[str, object] = {}
        label_cols = list(self.by_col)
        for j, v in enumerate(row):
            if v is None or (isinstance(v, str) and not v.strip()):
                continue
            if j in self.by_col:
                name = self.by_col[j]
            elif label_cols:
                near = min(label_cols, key=lambda c: (abs(c - j), c))
                if abs(near - j) > 2:
                    continue
                name = self.by_col[near]
            else:
                continue
            out.setdefault(name, v)
        return out


def _int(v, default=0):
    f = parse_amount(v)
    return int(f) if f is not None else default


def parse_r9_excel(path: str | Path, learned: dict[str, str] | None = None,
                   overrides: dict[str, dict] | None = None, progress=None) -> R9Result:
    import openpyxl
    path = Path(path)
    overrides = overrides or {}
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb.worksheets[0]

    docs: list[dict] = []
    dets: list[dict] = []
    st = dict(filas_leidas=0, filas_en_blanco=0, etiquetas_repetidas=0, subtotales_bloque=0,
              totales_documento=0, resumenes=0, total_general=None, hoja=ws.title, archivo=path.name)
    maps: dict[str, MappingResult] = {}
    cm_doc = cm_blk = cm_det = None
    expect = None
    cur_doc: dict | None = None
    cur_blk: dict = {}
    n_rows = ws.max_row or 0

    for i, row in enumerate(ws.iter_rows(values_only=True), start=1):
        if progress and i % 4000 == 0 and n_rows:
            progress(i / n_rows)
        if row is None or all(v is None or (isinstance(v, str) and not v.strip()) for v in row):
            st["filas_en_blanco"] += 1
            continue
        st["filas_leidas"] += 1
        kind = _kind(row)
        if kind == "doc_labels":
            if cm_doc is None:
                cm_doc = _ColMap("R9_DOC", row, learned, overrides.get("R9_DOC"))
                maps["R9_DOC"] = cm_doc.mapping
            else:
                st["etiquetas_repetidas"] += 1
            expect = "doc"
            continue
        if kind == "bloque_labels":
            if cm_blk is None:
                cm_blk = _ColMap("R9_BLOQUE", row, learned, overrides.get("R9_BLOQUE"))
                maps["R9_BLOQUE"] = cm_blk.mapping
            else:
                st["etiquetas_repetidas"] += 1
            expect = "bloque"
            continue
        if kind == "det_labels":
            if cm_det is None:
                cm_det = _ColMap("R9_DET", row, learned, overrides.get("R9_DET"))
                maps["R9_DET"] = cm_det.mapping
            else:
                st["etiquetas_repetidas"] += 1
            expect = "det"
            continue

        first_txt = next((norm_key(v) for v in row if isinstance(v, str) and v.strip()), "")
        if first_txt == "resumen":
            texts = [str(v) for v in row[1:] if isinstance(v, str) and v.strip() and norm_key(v) != "resumen"]
            if cur_doc is not None and texts:
                cur_doc["resumen"] = clean_text(" ".join(texts))
            st["resumenes"] += 1
            expect = None
            continue
        if first_txt == "totaldocumento":
            nums = [parse_amount(v) for v in row if not isinstance(v, str) and parse_amount(v) is not None]
            if cur_doc is not None and len(nums) >= 4:
                cur_doc["tot_doc_prev"], cur_doc["tot_doc_com"], cur_doc["tot_doc_dev"], cur_doc["tot_doc_pag"] = nums[:4]
            st["totales_documento"] += 1
            continue
        if first_txt == "total":
            nums = [parse_amount(v) for v in row if not isinstance(v, str) and parse_amount(v) is not None]
            # 'Total:' (con dos puntos) = subtotal de bloque; 'Total ' sin dos puntos al final = total general
            raw = next(str(v) for v in row if isinstance(v, str) and norm_key(v) == "total")
            if raw.strip().endswith(":"):
                st["subtotales_bloque"] += 1
            elif len(nums) >= 4:
                st["total_general"] = tuple(nums[:4])
            continue

        if expect == "doc" and cm_doc is not None:
            d = cm_doc.assign(row)
            cur_doc = _build_doc(d, len(docs) + 1)
            docs.append(cur_doc)
            cur_blk = {}
            expect = None
        elif expect == "bloque" and cm_blk is not None:
            b = cm_blk.assign(row)
            cur_blk = {k: (clean_text(v) if not isinstance(v, (int, float)) else str(int(v))) for k, v in b.items()}
            expect = None
        elif expect == "det" and cm_det is not None and cur_doc is not None:
            d = cm_det.assign(row)
            if not any(k.startswith("imp_") for k in d):
                continue
            dets.append(_build_det(d, cur_doc, cur_blk))
        # cualquier otra fila (título, nota) se ignora

    wb.close()
    doc_df = pd.DataFrame(docs)
    det_df = pd.DataFrame(dets)
    res = R9Result(doc_df, det_df, st, maps)
    _audit(res)
    return res


def _build_doc(d: dict, seq: int) -> dict:
    def txt(k):
        v = d.get(k)
        if v is None:
            return None
        return str(int(v)) if isinstance(v, float) and float(v).is_integer() else clean_text(v)
    out = dict(
        doc_seq=seq,
        tipo_mov=txt("tipo_mov"), regularizacion=txt("regularizacion"), entidad=txt("entidad"), da=txt("da"),
        n_prev=_int(d.get("n_prev")), n_com=_int(d.get("n_com")), n_dev=_int(d.get("n_dev")),
        n_pag=_int(d.get("n_pag")), n_sec=_int(d.get("n_sec")), clase=txt("clase"),
        sisin=txt("sisin"), sigade=txt("sigade"), sist=txt("sist"), tipo_doc=txt("tipo_doc"),
        nro_doc=txt("nro_doc"), nro_pago=txt("nro_pago"),
        fecha_aprobacion=pd.to_datetime(d.get("fecha_aprobacion"), errors="coerce"),
        fecha_firma=pd.to_datetime(d.get("fecha_firma"), errors="coerce"),
        total_autorizado=parse_amount(d.get("total_autorizado")) or 0.0,
        deducciones=parse_amount(d.get("deducciones")) or 0.0,
        multas=parse_amount(d.get("multas")) or 0.0,
        liquido_pagable=parse_amount(d.get("liquido_pagable")) or 0.0,
        estado=txt("estado"), resumen=None,
        tot_doc_prev=None, tot_doc_com=None, tot_doc_dev=None, tot_doc_pag=None,
    )
    out["n_sip"] = 0   # el Reporte 9 no lista gastos SIP (sin imputación presupuestaria): el 6.º componente es 0
    out["clave_c31"] = clave_c31(out["n_prev"], out["n_com"], out["n_dev"], out["n_pag"], out["n_sec"], out["n_sip"])
    return out


def _build_det(d: dict, doc: dict, blk: dict) -> dict:
    def txt(k):
        v = d.get(k)
        if v is None:
            return None
        return str(int(v)) if isinstance(v, float) and float(v).is_integer() else clean_text(v)
    prog, proy, act = txt("prog"), txt("proy"), txt("act")
    return dict(
        doc_seq=doc["doc_seq"], clave_c31=doc["clave_c31"],
        fte=blk.get("fte"), org=blk.get("org"), banco=blk.get("banco"), cuenta=blk.get("cuenta"), libreta=blk.get("libreta"),
        ue=txt("ue"), prog=prog, proy=proy, act=act, cat_prg=cat_prg_from_parts(prog, proy, act),
        objeto=txt("objeto"), ent_trans=txt("ent_trans"),
        imp_preventivo=parse_amount(d.get("imp_preventivo")) or 0.0,
        imp_compromiso=parse_amount(d.get("imp_compromiso")) or 0.0,
        imp_devengado=parse_amount(d.get("imp_devengado")) or 0.0,
        imp_pago=parse_amount(d.get("imp_pago")) or 0.0,
    )


def _audit(res: R9Result) -> None:
    """Autoverificación interna: suma de detalle vs 'Total Documento' y vs 'Total' general."""
    st = res.stats
    docs, det = res.docs, res.detalle
    st["documentos"] = len(docs)
    st["lineas_detalle"] = len(det)
    if det.empty:
        res.advertencias.append("El Reporte 9 no contiene líneas de detalle reconocibles.")
        return
    tot = det[["imp_preventivo", "imp_compromiso", "imp_devengado", "imp_pago"]].sum()
    st["suma_detalle"] = tuple(round(float(x), 2) for x in tot)
    g = st.get("total_general")
    if g:
        diffs = [round(float(a) - float(b), 2) for a, b in zip(st["suma_detalle"], g)]
        st["dif_vs_total_general"] = diffs
        if any(abs(x) > 0.01 for x in diffs):
            res.advertencias.append(f"La suma del detalle difiere del 'Total' del reporte: {diffs}")
    sums = det.groupby("doc_seq")[["imp_preventivo", "imp_compromiso", "imp_devengado", "imp_pago"]].sum()
    dd = docs.set_index("doc_seq").join(sums)
    chk = dd.dropna(subset=["tot_doc_prev"])
    bad = chk[((chk["imp_preventivo"] - chk["tot_doc_prev"]).abs() > 0.01) | ((chk["imp_devengado"] - chk["tot_doc_dev"]).abs() > 0.01)
              | ((chk["imp_pago"] - chk["tot_doc_pag"]).abs() > 0.01) | ((chk["imp_compromiso"] - chk["tot_doc_com"]).abs() > 0.01)]
    st["docs_con_total_inconsistente"] = len(bad)
    if len(bad):
        res.advertencias.append(f"{len(bad)} documentos tienen 'Total Documento' distinto de la suma de su detalle.")
    st["claves_c31_duplicadas"] = int(docs["clave_c31"].duplicated().sum())


def preview_mappings(path: str | Path, learned=None, overrides=None, max_rows: int = 400) -> dict[str, tuple[list[str], MappingResult]]:
    """Lee solo las primeras filas para proponer el mapeo de las tres filas de etiquetas del Reporte 9
    (documento, bloque Fte/Org, detalle) sin procesar todo el archivo. Devuelve {sección: (etiquetas, mapeo)}."""
    import openpyxl
    overrides = overrides or {}
    wb = openpyxl.load_workbook(Path(path), read_only=True, data_only=True)
    out: dict = {}
    names = {"doc_labels": "R9_DOC", "bloque_labels": "R9_BLOQUE", "det_labels": "R9_DET"}
    for i, row in enumerate(wb.worksheets[0].iter_rows(values_only=True)):
        if i > max_rows or len(out) == 3:
            break
        k = _kind(row)
        if k in names and names[k] not in out:
            labs = [t for _, t in _labels(row)]
            out[names[k]] = (labs, suggest_mapping(names[k], labs, learned, overrides.get(names[k])))
    wb.close()
    return out
