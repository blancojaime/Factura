"""Parser del Reporte 10 (Reporte de Pago a Beneficiarios por Cuenta, PDF del Módulo de Tesorería).

El PDF es una tabla de 20 columnas con filas de altura variable (la GLOSA ocupa varias líneas), números
largos partidos en dos líneas (cuenta, documento) y filas que se cortan entre páginas. Estrategia:

  1. Las fronteras de columna se leen de la fila de cabecera de la tabla (no están fijas en el código) y las
     etiquetas se emparejan con el motor de alias, de modo que un cambio de nombre no rompe la importación.
  2. Se trabaja a nivel de carácter (pdfplumber.chars) para separar campos que el PDF pega entre sí
     (p. ej. cod. banco '1014' + cuenta '1000001148').
  3. Cada registro empieza en la línea que trae un 'Nro. Cbte.' (113.1.1.1.0.0 o 132.0); las líneas siguientes
     (aunque estén en la página siguiente) son continuación y se unen normalizando los saltos de línea.
  4. Se capturan los totales del propio PDF para auditar la extracción.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from app.etl.columns import REPORT_FIELDS, MappingResult, suggest_mapping
from app.etl.keys import norm_cbte, norm_id
from app.utils.numfmt import clean_text, parse_amount

# Fronteras por defecto (hoja horizontal carta del SIGEP) si no se logra detectar la tabla de cabecera
DEFAULT_BOUNDS = [(20, 33), (33, 68), (68, 87), (87, 117), (117, 146), (146, 175), (175, 192), (192, 227), (227, 253),
                  (253, 307), (307, 354), (354, 494), (494, 524), (524, 554), (554, 588), (588, 618), (618, 663),
                  (663, 708), (708, 737), (737, 780)]
DEFAULT_HEADERS = ["Form", "Nro. Cbte.", "Cod Banco", "Cuenta Origen", "Nro. Pago", "Correlativo", "Tipo Doc.", "Documento",
                   "Nro. Acreedor", "Nombre o Razón Social", "Cta a Acreditar", "GLOSA", "Fecha Gen. Pago", "Fecha Anulación",
                   "Fecha Confirmación", "Fecha Estado", "Total Autorizado", "Total Liquido", "SIN", "Estado"]
CONCAT_FIELDS = {"fecha_gen_pago", "fecha_anulacion", "fecha_confirmacion", "fecha_estado", "sin", "estado", "nro_cbte", "cuenta_origen", "documento", "cta_acreditar", "cod_banco", "nro_pago", "correlativo",
                 "total_autorizado", "total_liquido"}
CBTE_RE = re.compile(r"^\d+(\.\d+)+$")
DATE_RE = re.compile(r"^\d{2}/\d{2}/\d{4}$")


@dataclass
class R10Result:
    df: pd.DataFrame
    stats: dict = field(default_factory=dict)
    mapping: MappingResult | None = None
    advertencias: list[str] = field(default_factory=list)

    @property
    def needs_review(self) -> bool:
        return bool(self.mapping and self.mapping.needs_review)


def _join_chars(chars: list[dict]) -> str:
    """Une caracteres ordenados por x insertando espacio cuando hay hueco apreciable."""
    chars = sorted(chars, key=lambda c: c["x0"])
    out, prev = [], None
    for c in chars:
        if prev is not None and c["text"] != " " and prev["text"] != " ":
            gap = c["x0"] - prev["x1"]
            if gap > max(1.0, 0.45 * (c["x1"] - c["x0"])) + 0.2:
                out.append(" ")
        out.append(c["text"])
        prev = c
    return re.sub(r"\s+", " ", "".join(out)).strip()


def assign_columns(line_chars: list[dict], bounds: list[tuple[float, float]]) -> dict[int, list[dict]]:
    """Reparte los caracteres de una línea entre columnas.

    - Una 'palabra' (racha de caracteres contiguos) se asigna ENTERA a la columna con la que más se solapa
      (el texto del PDF desborda a veces la celda: p. ej. 'CONCILIADO' invade la columna SIN).
    - Excepción: rachas puramente numéricas que cruzan una frontera (banco '1014' + cuenta '1000001148' llegan
      pegados) se parten carácter a carácter por su centro."""
    chars = sorted(line_chars, key=lambda c: c["x0"])
    runs, cur = [], []
    for ch in chars:
        if ch["text"] == " ":
            if cur:
                runs.append(cur); cur = []
            continue
        if cur and ch["x0"] - cur[-1]["x1"] > 1.0:
            runs.append(cur); cur = []
        cur.append(ch)
    if cur:
        runs.append(cur)

    def col_of(x):
        return next((i for i, (a, b) in enumerate(bounds) if a <= x < b), None)

    # una fecha pegada al final del texto de la glosa ('...MES26/02/202') se separa de ella
    split_runs = []
    for run in runs:
        t = "".join(c["text"] for c in run)
        m = re.match(r"^(.*[^\d/])(\d{2}/\d{2}/\d{1,4})$", t)
        if m and len(m.group(1)) >= 2:
            k = len(m.group(1))
            split_runs += [run[:k], run[k:]]
        else:
            split_runs.append(run)
    runs = split_runs

    out: dict[int, list[dict]] = {}
    for run in runs:
        text = "".join(c["text"] for c in run)
        x0, x1 = run[0]["x0"], run[-1]["x1"]
        if re.fullmatch(r"[\d.,()\-/]+", text) and col_of((run[0]["x0"] + run[0]["x1"]) / 2) != col_of((run[-1]["x0"] + run[-1]["x1"]) / 2):
            for ch in run:
                ci = col_of((ch["x0"] + ch["x1"]) / 2)
                if ci is not None:
                    out.setdefault(ci, []).append(ch)
            continue
        ov = [max(0.0, min(x1, b) - max(x0, a)) for a, b in bounds]
        ci = max(range(len(bounds)), key=lambda i: ov[i])
        if ov[ci] <= 0:
            continue
        out.setdefault(ci, []).extend(run)
        # un espacio entre rachas de la misma celda
        out[ci].append({"text": " ", "x0": x1, "x1": x1 + 1.5, "top": run[0]["top"]})
    return out


def detect_layout(page):
    """Lee de la cabecera de UNA página las fronteras de columna, las etiquetas y el borde inferior de la cabecera.
    El ancho de las columnas varía de una página a otra, por eso se detecta página por página.
    Para ir rápido se analiza solo la franja superior (la tabla de cabecera); si no aparece, se busca en toda la hoja.
    Devuelve (bounds, headers, header_bottom) o None si la página no trae tabla."""
    def buscar(pg):
        for t in pg.find_tables():
            ext = t.extract()
            hdr = ext[0] if ext else None
            if hdr and len(hdr) >= 15 and t.rows:
                cells = [c for c in t.rows[0].cells if c]
                if len(cells) == len(hdr):
                    return [(c[0], c[2]) for c in cells], [clean_text(h) for h in hdr], t.rows[0].bbox[3]
        return None
    try:
        return buscar(page.crop((0, 100, page.width, min(page.height, 220)))) or buscar(page)
    except Exception:  # noqa: BLE001
        return None


def parse_r10_pdf(path: str | Path, learned=None, overrides=None, progress=None) -> R10Result:
    import pdfplumber
    path = Path(path)
    recs: list[dict] = []
    subtot: list[dict] = []
    ctx = {"da": None, "tipo_formulario": None, "entidad": None}
    st = dict(archivo=path.name, paginas=0, lineas_cabecera_omitidas=0, filas_continuacion=0, totales_pdf=[], total_general=None)

    with pdfplumber.open(path) as pdf:
        first = next((lay for lay in (detect_layout(pg) for pg in pdf.pages[:5]) if lay), None)
        if first is None:
            first = (list(DEFAULT_BOUNDS), list(DEFAULT_HEADERS), 176.0)
            st["layout"] = "por defecto (no se detectó tabla)"
        bounds, heads, hb = first
        mapping = suggest_mapping("R10", heads, learned, overrides)
        names = {it.index: it.field for it in mapping.items.values() if it.index is not None}
        st["paginas"] = len(pdf.pages)
        cur: dict | None = None

        for pno, page in enumerate(pdf.pages, start=1):
            if progress:
                progress(pno / len(pdf.pages))
            lay = detect_layout(page)
            if lay:
                bounds, _h, hb = lay          # fronteras de ESTA página
            body = [c for c in page.chars if c["top"] >= 112]   # incluye líneas de contexto sobre la cabecera
            body.sort(key=lambda c: (c["top"], c["x0"]))
            # agrupar en líneas por proximidad vertical
            lines: list[list[dict]] = []
            for ch in body:
                if lines and abs(ch["top"] - lines[-1][0]["top"]) <= 2.2:
                    lines[-1].append(ch)
                else:
                    lines.append([ch])
            for ln in lines:
                full = _join_chars(ln)
                if not full:
                    continue
                top = ln[0]["top"]
                # ---- líneas de contexto (pueden aparecer sobre la cabecera o entre grupos) ----
                if re.match(r"^ENTIDAD:", full):
                    ctx["entidad"] = full.split(":", 1)[1].strip(); cur = None; continue
                if re.match(r"^D\.A\.:\s*\d", full):
                    ctx["da"] = full.split(":", 1)[1].strip(); cur = None; continue
                if re.match(r"^TIPO FORMULARIO:", full):
                    ctx["tipo_formulario"] = full.split(":", 1)[1].strip(); cur = None; continue
                if top < hb - 1:
                    continue                      # resto de la zona de cabecera de página
                if re.match(r"^Total\b", full) and re.search(r"\d\.\d{2}\s*$", full):
                    nums = re.findall(r"\(?-?[\d,]+\.\d{2}\)?", full)
                    label = re.sub(r"\(?-?[\d,]+\.\d{2}\)?", "", full).strip()
                    vals = [parse_amount(n, "us") for n in nums]
                    subtot.append(dict(etiqueta=label, total_autorizado=vals[0] if vals else None,
                                       total_liquido=vals[1] if len(vals) > 1 else None, pagina=pno))
                    if label.lower().startswith("total general"):
                        st["total_general"] = (vals[0] if vals else None, vals[1] if len(vals) > 1 else None)
                    cur = None
                    continue
                # ---- asignar caracteres a columnas ----
                cells = assign_columns(ln, bounds)
                texts = {names[i]: _join_chars(cs) for i, cs in cells.items() if i in names}
                cb = texts.get("nro_cbte", "").replace(" ", "")
                if cb and CBTE_RE.match(cb):
                    cur = {"pagina": pno, "da": ctx["da"], "tipo_formulario": ctx["tipo_formulario"], "entidad": ctx["entidad"]}
                    recs.append(cur)
                    for k, v in texts.items():
                        cur[k] = v
                    cur["nro_cbte"] = cb
                elif cur is not None:
                    st["filas_continuacion"] += 1
                    for k, v in texts.items():
                        sep = "" if k in CONCAT_FIELDS else " "
                        cur[k] = (cur.get(k, "") + sep + v).strip() if cur.get(k) else v
            page.flush_cache()                                   # libera memoria de la página ya procesada
    df = _finalize(recs)
    st["totales_pdf"] = subtot
    res = R10Result(df, st, mapping)
    _audit(res)
    return res


def _finalize(recs: list[dict]) -> pd.DataFrame:
    cols = [f.name for f in REPORT_FIELDS["R10"]]
    df = pd.DataFrame(recs)
    for c in cols + ["pagina", "da", "tipo_formulario", "entidad"]:
        if c not in df.columns:
            df[c] = None
    if df.empty:
        return df
    df["formulario"] = df["formulario"].map(lambda x: clean_text(x) or None)
    df["glosa"] = df["glosa"].map(clean_text)
    df["beneficiario"] = df["beneficiario"].map(clean_text)
    for c in ("cod_banco", "cuenta_origen", "documento", "cta_acreditar", "nro_acreedor"):
        df[c] = df[c].map(lambda x: re.sub(r"\s+", "", x) if isinstance(x, str) and x else None)
    for c in ("nro_pago", "correlativo"):
        df[c] = df[c].map(lambda x: norm_id(x) if isinstance(x, str) and x else None)
    for c in ("fecha_gen_pago", "fecha_anulacion", "fecha_confirmacion", "fecha_estado"):
        df[c] = pd.to_datetime(df[c].map(lambda x: x if isinstance(x, str) and DATE_RE.match(x.strip()) else None),
                               format="%d/%m/%Y", errors="coerce")
    for c in ("total_autorizado", "total_liquido"):
        df[c] = df[c].map(lambda x: parse_amount(x, "us") or 0.0).astype(float)
    # 'N' (SIN) + resto de un estado que se partió en dos líneas ('ANULADO_RECH' + 'AZO')
    sin_raw = df["sin"].map(lambda x: re.sub(r"\s+", "", x or ""))
    df["sin"] = sin_raw.map(lambda x: x[:1] or None)          # el indicador SIN es una sola letra (S/N)
    tail = sin_raw.map(lambda x: x[1:])
    df["estado"] = (df["estado"].fillna("").str.replace(" ", "") + tail).str.upper().replace("", None)
    # normalización de la clave de comprobante y componentes
    nb = df["nro_cbte"].map(norm_cbte)
    df["nro_cbte_norm"] = nb.map(lambda t: t[0])
    df["tipo_cbte"] = nb.map(lambda t: t[1])
    parts = df["nro_cbte_norm"].map(lambda s: s.split(".") if isinstance(s, str) else [])
    for i, name in enumerate(["n_prev", "n_com", "n_dev", "n_pag", "n_sec", "n_sip"]):
        df[name] = parts.map(lambda p, i=i: int(p[i]) if len(p) == 6 else None).astype("Int64")
    df["es_sip"] = (df["formulario"].eq("S")) | ((df["n_prev"] == 0) & (df["n_com"] == 0))
    df["clave_c31"] = df["nro_cbte_norm"].where(df["tipo_cbte"] == "C31")
    out_cols = (["pagina", "entidad", "da", "tipo_formulario"] + cols +
                ["nro_cbte_norm", "tipo_cbte", "clave_c31", "n_prev", "n_com", "n_dev", "n_pag", "n_sec", "n_sip", "es_sip"])
    return df[out_cols].reset_index(drop=True)


def _audit(res: R10Result) -> None:
    df, st = res.df, res.stats
    st["registros"] = len(df)
    if df.empty:
        res.advertencias.append("No se reconocieron registros en el PDF del Reporte 10.")
        return
    st["suma_total_autorizado"] = round(float(df["total_autorizado"].sum()), 2)
    st["suma_total_liquido"] = round(float(df["total_liquido"].sum()), 2)
    g = st.get("total_general")
    if g and g[0] is not None:
        st["dif_vs_total_general"] = (round(st["suma_total_autorizado"] - g[0], 2), round(st["suma_total_liquido"] - (g[1] or 0), 2))
        if any(abs(x) > 0.01 for x in st["dif_vs_total_general"]):
            res.advertencias.append("La suma de los registros extraídos difiere del 'Total General' impreso en el PDF: "
                                    f"{st['dif_vs_total_general']}. Revise anulados o filas cortadas.")
    for c in ("nro_pago", "beneficiario", "fecha_gen_pago"):
        n = int(df[c].isna().sum())
        if n:
            res.advertencias.append(f"{n} registros sin '{c}'.")
