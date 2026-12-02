"""Constructor de documentos Word con el estilo de JB Reportes SIGEP (usado por los manuales)."""
import subprocess
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "docs" / "img"
AZUL = RGBColor(0x14, 0x30, 0x5A)
VERDE = RGBColor(0x16, 0x7A, 0x3E)


class Manual:
    def __init__(self, titulo_cabecera: str):
        self.doc = d = Document()
        st = d.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(10.5)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
        for lvl, sz in ((1, 17), (2, 13), (3, 11.5)):
            h = d.styles[f"Heading {lvl}"]; h.font.name = "Calibri"; h.font.size = Pt(sz); h.font.color.rgb = AZUL; h.font.bold = True
        sec = d.sections[0]
        sec.page_width, sec.page_height = Cm(21.59), Cm(27.94)
        sec.left_margin = sec.right_margin = Cm(2.2); sec.top_margin = Cm(2.2); sec.bottom_margin = Cm(2.0)
        self.W = 21.59 - 4.4
        hp = sec.header.paragraphs[0]; hp.text = titulo_cabecera; hp.runs[0].font.size = Pt(8)
        fp = sec.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = fp.add_run("Página "); r.font.size = Pt(8); self._field(fp, "PAGE"); r = fp.add_run(" de "); r.font.size = Pt(8); self._field(fp, "NUMPAGES")

    @staticmethod
    def _field(par, instr):
        r = par.add_run()
        for t in ("begin", None, "end"):
            if t:
                e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), t); r._r.append(e)
            else:
                i = OxmlElement("w:instrText"); i.set(qn("xml:space"), "preserve"); i.text = instr; r._r.append(i)
        r.font.size = Pt(8)

    @staticmethod
    def shade(cell, color):
        pr = cell._tc.get_or_add_tcPr(); s = OxmlElement("w:shd")
        s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), color); pr.append(s)

    def portada(self, titulo, subtitulo, version):
        d = self.doc
        d.add_paragraph()
        p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(ROOT / "assets" / "jb_banner.jpg"), width=Cm(self.W))
        for _ in range(3):
            d.add_paragraph()
        p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(titulo); r.bold = True; r.font.size = Pt(28); r.font.color.rgb = AZUL
        p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run(subtitulo).font.size = Pt(16)
        for _ in range(8):
            d.add_paragraph()
        p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run(f"Versión {version}\nJB · Consultor Administrativo Financiero").font.size = Pt(11)
        d.add_page_break()

    def H(self, t, l=1):
        return self.doc.add_heading(t, l)

    def P(self, t, bold=False, italic=False, justify=True):
        p = self.doc.add_paragraph(); r = p.add_run(t); r.bold = bold; r.italic = italic
        if justify:
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_after = Pt(5)
        return p

    def B(self, items):
        for t in items:
            p = self.doc.add_paragraph(style="List Bullet")
            if isinstance(t, tuple):
                r = p.add_run(t[0]); r.bold = True; p.add_run(t[1])
            else:
                p.add_run(t)
            p.paragraph_format.space_after = Pt(2)

    def N(self, items):
        for i, t in enumerate(items, start=1):
            p = self.doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.9); p.paragraph_format.first_line_indent = Cm(-0.6); p.paragraph_format.space_after = Pt(2)
            r = p.add_run(f"{i}.  "); r.bold = True
            p.add_run(t)

    def IMG(self, name, cap, w=14.0):
        p = self.doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(IMG / name), width=Cm(min(w, self.W)))
        c = self.doc.add_paragraph(); c.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = c.add_run(cap); r.italic = True; r.font.size = Pt(8.5)

    def BOX(self, title, text, color="FFF4CE"):
        t = self.doc.add_table(rows=1, cols=1); t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.style = "Table Grid"
        c = t.cell(0, 0); self.shade(c, color)
        p = c.paragraphs[0]; r = p.add_run(title + "  "); r.bold = True
        p.add_run(text)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)

    def T(self, head, rows, widths, size=9):
        t = self.doc.add_table(rows=1, cols=len(head)); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
        lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); t._tbl.tblPr.append(lay)
        tot = sum(widths); cw = [self.W * w / tot for w in widths]
        for j, h in enumerate(head):
            c = t.rows[0].cells[j]; c.width = Cm(cw[j]); self.shade(c, "14305A")
            r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(size); r.font.color.rgb = RGBColor(255, 255, 255)
        for i, row in enumerate(rows):
            cells = t.add_row().cells
            for j, v in enumerate(row):
                cells[j].width = Cm(cw[j]); r = cells[j].paragraphs[0].add_run(str(v)); r.font.size = Pt(size)
                if i % 2:
                    self.shade(cells[j], "F2F5FA")
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)

    def pagebreak(self):
        self.doc.add_page_break()

    def guardar(self, nombre: str, pdf: bool = True):
        docs = ROOT / "docs"; docs.mkdir(exist_ok=True)
        out = docs / f"{nombre}.docx"
        self.doc.save(out)
        print("Word:", out)
        if pdf:
            try:
                subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(docs), str(out)], check=True, capture_output=True, timeout=240)
                print("PDF :", docs / f"{nombre}.pdf")
            except Exception as e:  # noqa: BLE001
                print("PDF no generado (requiere LibreOffice o Word):", e)
