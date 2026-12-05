"""Informe Ejecutivo en PDF (reportlab). Se genera directamente (no depende de Word ni de conversores)."""
from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas
from reportlab.platypus import (BaseDocTemplate, Frame, Image, KeepTogether, ListFlowable, ListItem, NextPageTemplate, PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle)

AZUL = colors.HexColor("#1F3864")


class _Numbered(canvas.Canvas):
    """Canvas que conoce el total de páginas para 'Página x de y'."""
    def __init__(self, *a, header_text="", **k):
        super().__init__(*a, **k)
        self._saved = []
        self.header_text = header_text

    def showPage(self):
        self._saved.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        n = len(self._saved)
        for st in self._saved:
            self.__dict__.update(st)
            self._pie(n)
            super().showPage()
        super().save()

    def _pie(self, n):
        if self._pageNumber == 1:
            return
        pw, ph = self._pagesize
        self.setFont("Helvetica", 8); self.setFillColor(colors.HexColor("#595959"))
        self.drawCentredString(pw / 2, 1.1 * cm, f"Página {self._pageNumber} de {n}")
        self.drawString(2 * cm, ph - 1.3 * cm, self.header_text)
        self.setStrokeColor(colors.HexColor("#BFBFBF")); self.line(2 * cm, ph - 1.45 * cm, pw - 2 * cm, ph - 1.45 * cm)


def generar_pdf(path: str | Path, portada: dict, bloques: list) -> Path:
    path = Path(path)
    ss = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=ss["Normal"], fontName="Helvetica", fontSize=9.5, leading=13, alignment=TA_JUSTIFY, spaceAfter=6)
    h1 = ParagraphStyle("h1", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=14, textColor=AZUL, spaceBefore=12, spaceAfter=6, keepWithNext=True)
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=11, textColor=AZUL, spaceBefore=8, spaceAfter=4, keepWithNext=True)
    note = ParagraphStyle("note", parent=body, fontName="Helvetica-Oblique", fontSize=8.5)
    cap = ParagraphStyle("cap", parent=body, fontName="Helvetica-Oblique", fontSize=8, alignment=TA_CENTER)
    c_title = ParagraphStyle("ct", parent=body, alignment=TA_CENTER, fontName="Helvetica-Bold", fontSize=22, leading=28, textColor=AZUL)
    c_ent = ParagraphStyle("ce", parent=c_title, fontSize=18, leading=22)
    c_sub = ParagraphStyle("cs", parent=body, alignment=TA_CENTER, fontSize=14, leading=18)
    W = letter[0] - 4 * cm
    ls = landscape(letter)
    Wl = ls[0] - 3.2 * cm
    doc = BaseDocTemplate(str(path), pagesize=letter, title=portada["titulo"], author=portada["entidad"])
    doc.addPageTemplates([
        PageTemplate(id="portrait", frames=[Frame(2 * cm, 1.8 * cm, W, letter[1] - 4.0 * cm, id="fp", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)], pagesize=letter),
        PageTemplate(id="landscape", frames=[Frame(1.6 * cm, 1.8 * cm, Wl, ls[1] - 3.8 * cm, id="fl", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)], pagesize=ls)])
    Wcur = W
    analis_style = ParagraphStyle("an", parent=body, fontSize=8.8, leading=11.5, spaceAfter=0)
    S = []
    # carátula
    S.append(Spacer(1, 2 * cm))
    logo = portada.get("logo")
    if logo and Path(logo).exists():
        im = Image(str(logo)); r = im.imageWidth / im.imageHeight
        im.drawHeight = 3.2 * cm; im.drawWidth = 3.2 * cm * r; im.hAlign = "CENTER"; S.append(im); S.append(Spacer(1, .5 * cm))
    S.append(Paragraph(escape(portada["entidad"].upper()), c_ent))
    if portada.get("codigo"):
        S.append(Paragraph(f"Código SIGEP: {escape(str(portada['codigo']))}", c_sub))
    S.append(Spacer(1, 4.5 * cm))
    S.append(Paragraph(escape(portada["titulo"]), c_title)); S.append(Spacer(1, .6 * cm))
    S.append(Paragraph(escape(portada["subtitulo"]), c_sub)); S.append(Spacer(1, 8 * cm))
    S.append(Paragraph(escape(f"{portada.get('ciudad') + ', ' if portada.get('ciudad') else ''}{portada['fecha']}"), c_sub))
    S.append(PageBreak())

    for b in bloques:
        k = b[0]
        if k == "h1":
            S.append(Paragraph(escape(b[1]), h1))
        elif k == "h2":
            S.append(Paragraph(escape(b[1]), h2))
        elif k == "p":
            S.append(Paragraph(escape(b[1]), body))
        elif k == "note":
            S.append(Paragraph(escape(b[1]), note))
        elif k == "bullets":
            S.append(ListFlowable([ListItem(Paragraph(escape(x), body), leftIndent=12) for x in b[1]], bulletType="bullet", start="•", leftIndent=12))
        elif k == "img":
            _, img, w_cm, caption = b
            im = Image(str(img)); r = im.imageHeight / im.imageWidth
            w = min(w_cm * cm, W); h = w * r
            if h > 14.0 * cm:                                  # nunca más alto que el marco de la página (también apaisada)
                h = 14.0 * cm; w = h / r
            im.drawWidth = w; im.drawHeight = h; im.hAlign = "CENTER"
            S.append(KeepTogether([im, Paragraph(escape(caption), cap), Spacer(1, 6)]))
        elif k == "table":
            S.append(_tabla(b[1], Wcur)); S.append(Spacer(1, 8))
        elif k == "orient":
            S.append(NextPageTemplate(b[1])); S.append(PageBreak())
            Wcur = Wl if b[1] == "landscape" else W
        elif k == "analisis":
            a = b[1]
            filas = []
            for titulo, clave in (("Interpretación de los datos", "interpretacion"), ("Conclusión", "conclusion")):
                if a.get(clave):
                    filas.append([Paragraph(f"<font color='#167A3E'><b>{titulo}.</b></font> {escape(a[clave])}", analis_style)])
            if a.get("recomendacion"):
                items = "".join(f"<br/>• {escape(x)}" for x in a["recomendacion"])
                filas.append([Paragraph(f"<font color='#167A3E'><b>Recomendaciones de estrategia de ejecución</b></font>{items}", analis_style)])
            t = Table(filas, colWidths=[Wcur])
            t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#EEF6EA")), ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#9CC48A")),
                                   ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6)]))
            S.append(t); S.append(Spacer(1, 8))
        elif k == "firmas":
            data = [["\n\n______________________________"] * len(b[1]),
                    [Paragraph(f"<b>{escape(n or '(nombre)')}</b><br/>{escape(c)}", ParagraphStyle('f', parent=body, alignment=TA_CENTER, fontSize=8.5, leading=11)) for n, c in b[1]]]
            t = Table(data, colWidths=[W / len(b[1])] * len(b[1]))
            t.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
            S.append(Spacer(1, 1.5 * cm)); S.append(KeepTogether([t]))
    doc.build(S, canvasmaker=lambda *a, **k: _Numbered(*a, header_text=f"{portada['entidad']} · {portada['titulo'].capitalize()}", **k))
    return path


def _tabla(spec: dict, W: float):
    head, rows, widths, align = spec["head" if "head" in spec else "header"], spec["rows"], spec["widths"], spec["align"]
    fs = spec.get("font", 8)
    tot = sum(widths)
    cw = [W * w / tot for w in widths]
    ps = {a: ParagraphStyle("t" + a, fontName="Helvetica", fontSize=fs, leading=fs + 2, alignment={"r": 2, "c": 1, "l": 0}[a]) for a in "rcl"}
    hs = ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=fs, leading=fs + 2, alignment=1, textColor=colors.white)
    data = [[Paragraph(escape(h), hs) for h in head]]
    for i, row in enumerate(rows):
        last = spec.get("total") and i == len(rows) - 1
        data.append([Paragraph(("<b>%s</b>" if last else "%s") % escape(str(v)), ps[align[j]]) for j, v in enumerate(row)])
    t = Table(data, colWidths=cw, repeatRows=1)
    sty = [("BACKGROUND", (0, 0), (-1, 0), AZUL), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#BFBFBF")),
           ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2), ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]
    for i in range(1, len(data)):
        if i % 2 == 0:
            sty.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#F2F5FA")))
    if spec.get("total"):
        sty.append(("BACKGROUND", (0, len(data) - 1), (-1, len(data) - 1), colors.HexColor("#D9E1F2")))
    t.setStyle(TableStyle(sty))
    return t
