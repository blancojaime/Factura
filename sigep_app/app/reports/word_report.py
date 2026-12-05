"""Informe Ejecutivo en Word (.docx) con python-docx."""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

AZUL = RGBColor(0x1F, 0x38, 0x64)


def _shade(cell, color: str):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), color)
    tcPr.append(shd)


def _field(par, instr: str):
    run = par.add_run()
    for t, txt in (("begin", None), (None, instr), ("end", None)):
        if t:
            el = OxmlElement("w:fldChar"); el.set(qn("w:fldCharType"), t); run._r.append(el)
        else:
            it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = txt; run._r.append(it)
    run.font.size = Pt(8)


def _repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader"); el.set(qn("w:val"), "true"); trPr.append(el)


def _no_split(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:cantSplit"); el.set(qn("w:val"), "true"); trPr.append(el)


def generar_docx(path: str | Path, portada: dict, bloques: list) -> Path:
    path = Path(path)
    doc = Document()
    st = doc.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(10)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.59), Cm(27.94)
    sec.left_margin = sec.right_margin = Cm(2.0); sec.top_margin = Cm(2.2); sec.bottom_margin = Cm(2.0)
    avail = [21.59 - 4.0]            # ancho útil actual (cambia en las secciones apaisadas)

    # ---- encabezado / pie
    hp = sec.header.paragraphs[0]
    hp.text = f"{portada['entidad']} · {portada['titulo'].capitalize()}"
    hp.runs[0].font.size = Pt(8); hp.runs[0].font.color.rgb = RGBColor(0x59, 0x59, 0x59)
    fp = sec.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run("Página "); r.font.size = Pt(8)
    _field(fp, "PAGE"); r2 = fp.add_run(" de "); r2.font.size = Pt(8); _field(fp, "NUMPAGES")

    # ---- carátula
    for _ in range(2):
        doc.add_paragraph()
    logo = portada.get("logo")
    if logo and Path(logo).exists():
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(logo), height=Cm(3.2))
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(portada["entidad"].upper()); r.bold = True; r.font.size = Pt(18); r.font.color.rgb = AZUL
    if portada.get("codigo"):
        p = doc.add_paragraph(f"Código SIGEP: {portada['codigo']}"); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for _ in range(4):
        doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(portada["titulo"]); r.bold = True; r.font.size = Pt(22); r.font.color.rgb = AZUL
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(portada["subtitulo"]); r.font.size = Pt(14)
    for _ in range(8):
        doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run(f"{portada.get('ciudad') + ', ' if portada.get('ciudad') else ''}{portada['fecha']}").font.size = Pt(11)
    doc.add_page_break()

    # ---- cuerpo
    for b in bloques:
        kind = b[0]
        if kind == "h1":
            h = doc.add_heading(b[1], level=1)
            for r in h.runs:
                r.font.color.rgb = AZUL; r.font.size = Pt(14); r.font.name = "Calibri"
        elif kind == "h2":
            h = doc.add_heading(b[1], level=2)
            for r in h.runs:
                r.font.color.rgb = AZUL; r.font.size = Pt(11); r.font.name = "Calibri"
        elif kind == "p":
            p = doc.add_paragraph(b[1]); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.space_after = Pt(6)
        elif kind == "note":
            p = doc.add_paragraph(); r = p.add_run(b[1]); r.italic = True; r.font.size = Pt(8.5)
        elif kind == "bullets":
            for it in b[1]:
                p = doc.add_paragraph(it, style="List Bullet"); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        elif kind == "img":
            _, img, w_cm, cap = b
            p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            from PIL import Image as _PI
            with _PI.open(str(img)) as _im:
                _r = _im.height / _im.width
            _w = min(w_cm, avail[0])
            if _w * _r > 14.0:                                  # no más alto que la página (también apaisada)
                _w = 14.0 / _r
            p.add_run().add_picture(str(img), width=Cm(_w))
            c = doc.add_paragraph(); c.alignment = WD_ALIGN_PARAGRAPH.CENTER
            rr = c.add_run(cap); rr.italic = True; rr.font.size = Pt(8)
        elif kind == "table":
            _tabla(doc, b[1], avail[0])
        elif kind == "analisis":
            _analisis(doc, b[1])
        elif kind == "orient":
            ns = doc.add_section(WD_SECTION.NEW_PAGE)
            if b[1] == "landscape":
                ns.orientation = WD_ORIENT.LANDSCAPE; ns.page_width, ns.page_height = Cm(27.94), Cm(21.59)
                ns.left_margin = ns.right_margin = Cm(1.6); ns.top_margin = Cm(2.0); ns.bottom_margin = Cm(1.8)
                avail[0] = 27.94 - 3.2
            else:
                ns.orientation = WD_ORIENT.PORTRAIT; ns.page_width, ns.page_height = Cm(21.59), Cm(27.94)
                ns.left_margin = ns.right_margin = Cm(2.0); ns.top_margin = Cm(2.2); ns.bottom_margin = Cm(2.0)
                avail[0] = 21.59 - 4.0
        elif kind == "firmas":
            doc.add_paragraph(); doc.add_paragraph()
            tb = doc.add_table(rows=2, cols=len(b[1])); tb.alignment = WD_TABLE_ALIGNMENT.CENTER
            for j, (nom, cargo) in enumerate(b[1]):
                c1, c2 = tb.cell(0, j), tb.cell(1, j)
                c1.paragraphs[0].text = "\n\n______________________________"
                c1.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
                p = c2.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                r = p.add_run((nom or "(nombre)") + "\n"); r.bold = True; r.font.size = Pt(9)
                r = p.add_run(cargo); r.font.size = Pt(8.5)
    doc.save(path)
    return path


def _tabla(doc, spec: dict, avail_cm: float):
    head, rows, widths, align = spec["header"], spec["rows"], spec["widths"], spec["align"]
    n = len(head)
    tot = sum(widths)
    cw = [avail_cm * w / tot for w in widths]
    tb = doc.add_table(rows=1, cols=n)
    tb.style = "Table Grid"; tb.alignment = WD_TABLE_ALIGNMENT.CENTER
    tb.autofit = False
    lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); tb._tbl.tblPr.append(lay)     # anchos fijos (Word y LibreOffice)
    for j, col in enumerate(tb.columns):
        col.width = Cm(cw[j])
    fs = Pt(spec.get("font", 8))
    for j, h in enumerate(head):
        c = tb.rows[0].cells[j]; c.width = Cm(cw[j]); _shade(c, "1F3864")
        p = c.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(h); r.bold = True; r.font.size = fs; r.font.color.rgb = RGBColor(255, 255, 255)
    _repeat_header(tb.rows[0])
    for i, row in enumerate(rows):
        last = spec.get("total") and i == len(rows) - 1
        cells = tb.add_row().cells
        _no_split(tb.rows[-1])
        for j, v in enumerate(row):
            c = cells[j]; c.width = Cm(cw[j])
            p = c.paragraphs[0]
            p.alignment = {"r": WD_ALIGN_PARAGRAPH.RIGHT, "c": WD_ALIGN_PARAGRAPH.CENTER}.get(align[j], WD_ALIGN_PARAGRAPH.LEFT)
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(str(v)); r.font.size = fs; r.bold = bool(last)
            if last:
                _shade(c, "D9E1F2")
            elif i % 2 == 1:
                _shade(c, "F2F5FA")
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def _analisis(doc, a: dict):
    """Recuadro sombreado: Interpretación · Conclusión · Recomendaciones."""
    t = doc.add_table(rows=1, cols=1); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = t.cell(0, 0); _shade(c, "EEF6EA")
    first = True
    for titulo, clave in (("Interpretación de los datos", "interpretacion"), ("Conclusión", "conclusion")):
        if not a.get(clave):
            continue
        p = c.paragraphs[0] if first else c.add_paragraph()
        first = False
        r = p.add_run(titulo + ". "); r.bold = True; r.font.size = Pt(9); r.font.color.rgb = RGBColor(0x16, 0x7A, 0x3E)
        r2 = p.add_run(a[clave]); r2.font.size = Pt(9)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY; p.paragraph_format.space_after = Pt(3)
    if a.get("recomendacion"):
        p = c.add_paragraph(); r = p.add_run("Recomendaciones de estrategia de ejecución"); r.bold = True; r.font.size = Pt(9); r.font.color.rgb = RGBColor(0x16, 0x7A, 0x3E)
        p.paragraph_format.space_after = Pt(1)
        for it in a["recomendacion"]:
            q = c.add_paragraph(style="List Bullet"); rr = q.add_run(it); rr.font.size = Pt(8.5); q.paragraph_format.space_after = Pt(1)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
