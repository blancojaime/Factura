"""Lector del PDF de control 'Devengado por Categoría Programática' (REgaC31Xcatpro).

Es el mismo Reporte 9 impreso por SIGEP en PDF. Sirve como *testigo independiente*: se extraen los documentos
(C-31), sus totales y el total general impresos por el propio sistema y se comparan contra lo que produjo la
lectura del Excel, detectando documentos faltantes/sobrantes y diferencias de importes.
Usa PyMuPDF (rápido, 700+ páginas en segundos) y, si no está instalado, pdfplumber.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from app.etl.keys import clave_c31
from app.utils.numfmt import parse_amount

AMT = r"\(?[\d,]+\.\d{2}\)?"
DT = r"\d{2}/\d{2}/\d{4} \d{2}:\d{2}:\d{2}"
DOC_RE = re.compile(
    rf"^(?P<tipo>[A-Za-zÁÉÍÓÚáéíóúñ]+)\s+(?P<reg>SI|NO)\s+(?P<ent>\d+)\s+(?P<da>\d+)\s+(?P<prev>\d+)\s+(?P<com>\d+)\s+"
    rf"(?P<dev>\d+)\s+(?P<pag>\d+)\s+(?P<sec>\d+)\s+(?P<c>\d+)\s+(?P<mid>.*?)\s*(?:(?P<fa>{DT})\s+)?(?:(?P<ff>{DT})\s+)?"
    rf"(?P<ta>{AMT})\s+(?P<ded>{AMT})\s+(?P<mul>{AMT})\s+(?P<liq>{AMT})\s+(?P<estado>\S+)\s*$")
TOTDOC_RE = re.compile(rf"^Total Documento:\s*(?P<a>{AMT})\s+(?P<b>{AMT})\s+(?P<c>{AMT})\s+(?P<d>{AMT})\s*$")
TOTAL_RE = re.compile(rf"^Total\s+(?P<a>{AMT})\s+(?P<b>{AMT})\s+(?P<c>{AMT})\s+(?P<d>{AMT})\s*$")


@dataclass
class ControlPDF:
    docs: pd.DataFrame
    total_general: tuple | None
    paginas: int
    archivo: str
    fecha_hasta: str | None = None
    advertencias: list[str] = field(default_factory=list)


def _lines_pymupdf(path, progress):
    import warnings
    warnings.filterwarnings("ignore")
    import pymupdf
    doc = pymupdf.open(path)
    n = len(doc)
    for i in range(n):
        if progress and i % 25 == 0:
            progress(i / n)
        page = doc[i]
        rot = page.rotation_matrix                      # el SIGEP imprime esta hoja rotada 90°: se endereza
        words = []
        for w in page.get_text("words"):
            r = pymupdf.Rect(w[:4]) * rot
            r.normalize()
            words.append((r.x0, r.y0, r.x1, r.y1, w[4]))
        words.sort(key=lambda w: (round(w[1] / 2.0), w[0]))
        lines: list[list] = []
        for w in words:
            if lines and abs(w[1] - lines[-1][0][1]) <= 2.2:
                lines[-1].append(w)
            else:
                lines.append([w])
        yield i + 1, [" ".join(x[4] for x in sorted(ln, key=lambda x: x[0])) for ln in lines], n


def _lines_pdfplumber(path, progress):
    import pdfplumber
    with pdfplumber.open(path) as pdf:
        n = len(pdf.pages)
        for i, pg in enumerate(pdf.pages):
            if progress and i % 10 == 0:
                progress(i / n)
            yield i + 1, (pg.extract_text() or "").splitlines(), n


def parse_control_pdf(path: str | Path, progress=None) -> ControlPDF:
    path = Path(path)
    try:
        import pymupdf  # noqa: F401
        gen = _lines_pymupdf(str(path), progress)
    except ImportError:
        gen = _lines_pdfplumber(str(path), progress)
    docs: list[dict] = []
    total = None
    fecha_hasta = None
    npag = 0
    for pno, lines, npag in gen:
        for ln in lines:
            ln = re.sub(r"\s+", " ", ln).strip()
            if fecha_hasta is None:
                m = re.search(r"Hasta:\s*(\d{2}/\d{2}/\d{4})", ln)
                if m:
                    fecha_hasta = m.group(1)
            m = DOC_RE.match(ln)
            if m:
                mid = m.group("mid").split()
                sist = next((t for t in mid if re.fullmatch(r"[A-Z]{3}", t)), None)
                after = mid[mid.index(sist) + 1:] if sist in mid else []
                docs.append(dict(
                    pagina=pno, tipo_mov=m.group("tipo"), regularizacion=m.group("reg"),
                    n_prev=int(m.group("prev")), n_com=int(m.group("com")), n_dev=int(m.group("dev")),
                    n_pag=int(m.group("pag")), n_sec=int(m.group("sec")), sist=sist,
                    nro_doc=after[1] if len(after) > 1 else None,
                    nro_pago=after[2] if len(after) > 2 else None,
                    total_autorizado=parse_amount(m.group("ta"), "us"), estado=m.group("estado"),
                    clave_c31=clave_c31(m.group("prev"), m.group("com"), m.group("dev"), m.group("pag"), m.group("sec"), 0),
                    tot_prev=None, tot_com=None, tot_dev=None, tot_pag=None))
                continue
            m = TOTDOC_RE.match(ln)
            if m and docs:
                v = [parse_amount(m.group(k), "us") for k in "abcd"]
                docs[-1].update(tot_prev=v[0], tot_com=v[1], tot_dev=v[2], tot_pag=v[3])
                continue
            m = TOTAL_RE.match(ln)
            if m:
                total = tuple(parse_amount(m.group(k), "us") for k in "abcd")
    df = pd.DataFrame(docs)
    res = ControlPDF(df, total, npag, path.name, fecha_hasta)
    if df.empty:
        res.advertencias.append("No se reconocieron documentos en el PDF de control.")
    return res


def compare_with_r9(ctrl: ControlPDF, r9_docs: pd.DataFrame, r9_det: pd.DataFrame, tol: float = 0.01) -> dict:
    """Compara el PDF de control con la lectura del Excel del Reporte 9. Devuelve un diccionario auditable."""
    out: dict = {"archivo": ctrl.archivo, "paginas": ctrl.paginas, "fecha_hasta": ctrl.fecha_hasta, "checks": []}

    def add(nombre, esperado, obtenido, ok=None, detalle=""):
        if ok is None:
            ok = (abs(esperado - obtenido) <= tol) if isinstance(esperado, (int, float)) else esperado == obtenido
        out["checks"].append(dict(control=nombre, pdf=esperado, excel=obtenido, ok=bool(ok), detalle=detalle))

    p = ctrl.docs
    add("Cantidad de documentos C-31", len(p), len(r9_docs))
    sums = r9_det[["imp_preventivo", "imp_compromiso", "imp_devengado", "imp_pago"]].sum()
    if ctrl.total_general:
        for nom, v, col in zip(("Total Preventivo", "Total Compromiso", "Total Devengado", "Total Pagado"),
                               ctrl.total_general, sums.index):
            add(nom, round(v, 2), round(float(sums[col]), 2))
    if not p.empty:
        sp, se = set(p["clave_c31"]), set(r9_docs["clave_c31"])
        out["solo_pdf"] = sorted(sp - se)
        out["solo_excel"] = sorted(se - sp)
        add("Documentos presentes en ambos", len(sp), len(sp & se), ok=(sp == se),
            detalle=f"solo PDF: {len(sp - se)} · solo Excel: {len(se - sp)}")
        j = p.merge(r9_docs[["clave_c31", "total_autorizado", "estado", "nro_pago"]], on="clave_c31", suffixes=("_pdf", "_xls"))
        bad_m = j[(j["total_autorizado_pdf"] - j["total_autorizado_xls"]).abs() > tol]
        bad_e = j[j["estado_pdf"] != j["estado_xls"]]
        add("Total autorizado por documento", 0, len(bad_m), ok=bad_m.empty, detalle=f"{len(bad_m)} documentos con diferencia")
        add("Estado por documento", 0, len(bad_e), ok=bad_e.empty, detalle=f"{len(bad_e)} documentos con estado distinto")
        out["dif_monto"] = bad_m[["clave_c31", "total_autorizado_pdf", "total_autorizado_xls"]]
        out["dif_estado"] = bad_e[["clave_c31", "estado_pdf", "estado_xls"]]
    out["ok"] = all(c["ok"] for c in out["checks"])
    return out
