"""Folleto de distribución: docs/Folleto_JB_Reportes_SIGEP.(pdf|docx)   ·   python tools/generar_folleto.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.config import APP_VERSION  # noqa: E402

DOCS, IMG = ROOT / "docs", ROOT / "docs" / "img"
LINK = "github.com/blancojaime/Factura  ›  carpeta «descargas»"
LEMA = "Del reporte del SIGEP a la decisión, en minutos."
VENTAJAS = [
    ("Trabaja sin conexión", "100 % local en su computadora: sus datos nunca salen de la entidad. Solo necesita internet para instalar."),
    ("Lee los reportes tal como salen del SIGEP", "Reportes 1, 7, 8, 9 (Excel) y 10 (PDF) sin modificarlos: elimina títulos, subtotales, cabeceras repetidas y celdas combinadas."),
    ("Cruza todo automáticamente", "Relaciona el gasto (C-31) con Tesorería y con el cheque emitido; restaura proyectos y partidas truncados por el SIGEP; concilia al centavo."),
    ("Tablas planas listas para analizar", "Excel con filtros y fechas reales para tablas dinámicas, auditoría y control: ejecución, integral presupuesto-tesorería, pagos y cheques."),
    ("Informes ejecutivos en Word, PDF y Excel", "De lo general a lo específico, con interpretación, conclusión y recomendaciones de estrategia en cada cuadro."),
    ("Control de planillas y deudas de sueldos", "Empleados por mes, líquido pagable por beneficiario, retenciones, estado de pago e identificación de meses sin pago."),
    ("Preventivos y compromisos por apertura programática", "Saldos por comprometer, devengar y pagar con subtotales por categoría: sepa qué falta ejecutar y dónde."),
    ("Cheques: entrega y conciliación", "Nº de cheque, recibo, fecha de entrega, conciliación y estado de cada C-31 de gasto; detecta cheques sin cobrar."),
    ("Se adapta si el SIGEP cambia", "Validación inteligente de columnas: propone el emparejamiento, usted confirma y la aplicación lo recuerda."),
    ("Verificación incorporada", "Controles contra el PDF «Devengado por Cat. Prog.», diferencias R1–R9 explicadas y alertas de gestión."),
    ("Normaliza planillas salariales", "Una carpeta con muchos Excel de planillas, de uno o varios meses, se une en UNA tabla plana con el mes al final y la denominación de la apertura programática (Reporte 7)."),
    ("Instalación, licencia e historial simples", "Instalador único, activación por llave por equipo, historial y respaldos con un clic, manuales y videos de capacitación incluidos."),
]
ENTREGA = ["Tablas planas: Ejecución · Integral Presupuesto-Tesorería · Pagos (R10) · Cheques (R8)", "Informe de Ejecución Presupuestaria y Financiera (Word y PDF)",
           "Informe de Planillas de Sueldos (Word y PDF)", "Tabla plana de planillas salariales de varios meses (módulo 7)", "Anexos Excel con fórmulas vivas: 14 hojas, incl. Detalle C-31, Planillas y Prev y Compromisos",
           "Auditoría contra el PDF de control y control R1 vs R7"]
PASOS = ["Instale con JB_Reportes_SIGEP_Instalador.exe y active su licencia.", "Arrastre sus reportes del SIGEP a la ventana y escriba la fecha de corte.",
         "Pulse «Procesar»: obtenga tablas e informes listos para firmar."]
NOV = ["Reporte 8 · Cheques (ACR / EGA / PLA) relacionado con el C-31", "Hoja «Planillas» con subtotales por beneficiario", "Informe de Planillas con detección de deudas",
       "Hoja «Prev y Compromisos» por apertura programática", "NUEVO v1.6 · Planillas salariales del SIGEP: carpeta de Excel → una tabla plana con período de pago y mes"]


def pdf():
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm
    from reportlab.pdfgen import canvas
    c = canvas.Canvas(str(DOCS / "Folleto_JB_Reportes_SIGEP.pdf"), pagesize=A4)
    W, H = A4
    AZ, VE, GR = colors.HexColor("#14305A"), colors.HexColor("#167A3E"), colors.HexColor("#EAF0F6")

    def txt(x, y, s, font="Helvetica", size=9, col=colors.black, w=None, lead=None):
        from reportlab.lib.utils import simpleSplit
        lead = lead or size * 1.25
        for ln in (simpleSplit(s, font, size, w) if w else [s]):
            c.setFont(font, size); c.setFillColor(col); c.drawString(x, y, ln); y -= lead
        return y

    def banner(sub):
        c.setFillColor(AZ); c.rect(0, H - 5.2 * cm, W, 5.2 * cm, fill=1, stroke=0)
        c.setFillColor(VE); c.rect(0, H - 5.5 * cm, W, 0.3 * cm, fill=1, stroke=0)
        c.drawImage(str(ROOT / "assets" / "jb_icon.png"), 1.5 * cm, H - 4.4 * cm, 3.2 * cm, 3.2 * cm, mask="auto")
        txt(5.4 * cm, H - 2.4 * cm, "JB Reportes SIGEP", "Helvetica-Bold", 30, colors.white)
        txt(5.4 * cm, H - 3.3 * cm, sub, "Helvetica-Oblique", 12.5, colors.white)
        txt(5.4 * cm, H - 4.2 * cm, f"Versión {APP_VERSION} · Windows · sin conexión", "Helvetica", 9.5, colors.HexColor("#BFD3EA"))
    banner(LEMA)
    y = H - 6.6 * cm
    y = txt(1.5 * cm, y, "Convierta los reportes del SIGEP en información para decidir", "Helvetica-Bold", 14, AZ)
    y = txt(1.5 * cm, y - 2, "Consolida Reportes 1, 7, 8, 9 y 10, los limpia, los relaciona por C-31 y entrega tablas planas e informes ejecutivos con análisis, "
                             "conclusión y recomendación: lo que hoy toma días, en minutos y sin errores de transcripción.", "Helvetica", 10, w=W - 3 * cm)
    y -= 0.4 * cm
    cw, ch = (W - 3.6 * cm) / 2, 2.35 * cm
    for i, (t, d) in enumerate(VENTAJAS):
        x = 1.5 * cm + (i % 2) * (cw + 0.6 * cm)
        yy = y - (i // 2) * (ch + 0.25 * cm)
        c.setFillColor(GR); c.roundRect(x, yy - ch, cw, ch, 6, fill=1, stroke=0)
        c.setFillColor(VE); c.rect(x, yy - ch, 0.18 * cm, ch, fill=1, stroke=0)
        c.setFillColor(VE); c.circle(x + 0.8 * cm, yy - 0.6 * cm, 0.28 * cm, fill=1, stroke=0)
        txt(x + 0.65 * cm, yy - 0.72 * cm, str(i + 1), "Helvetica-Bold", 8, colors.white)
        yb = txt(x + 1.35 * cm, yy - 0.55 * cm, t, "Helvetica-Bold", 9.2, AZ, w=cw - 1.6 * cm)
        txt(x + 1.35 * cm, yb - 0.05 * cm, d, "Helvetica", 7.8, colors.HexColor("#333333"), w=cw - 1.6 * cm, lead=9.6)
    c.setFont("Helvetica", 7.5); c.setFillColor(colors.grey); c.drawCentredString(W / 2, 1.0 * cm, "Los datos de ejemplo del manual son ficticios.  ·  Página 1 de 2")
    c.showPage()
    banner("Lo que obtiene · Cómo empezar")
    y = H - 6.8 * cm
    y = txt(1.5 * cm, y, "Capturas del producto", "Helvetica-Bold", 13, AZ)
    x = 1.5 * cm
    for nm, wd in (("r02_resumen.png", 5.6), ("p02_mensual.png", 5.6), ("p03_matriz.png", 5.6)):
        from PIL import Image
        im = Image.open(IMG / nm); hh = wd * cm * im.height / im.width
        c.setStrokeColor(colors.HexColor("#B8C4D2")); c.rect(x, y - hh - 0.2 * cm, wd * cm, hh, fill=0)
        c.drawImage(str(IMG / nm), x, y - hh - 0.2 * cm, wd * cm, hh)
        x += (wd + 0.35) * cm
    y -= 8.2 * cm
    txt(1.5 * cm, y, "Informe de ejecución · Informe de planillas · Mapa de calor por beneficiario y mes", "Helvetica-Oblique", 8, colors.grey)
    y -= 0.9 * cm
    c.setFillColor(AZ); c.setFont("Helvetica-Bold", 13); c.drawString(1.5 * cm, y, "¿Qué entrega?")
    yy = y - 0.6 * cm
    for e in ENTREGA:
        yy = txt(1.7 * cm, yy, "•  " + e, "Helvetica", 9.2, w=W / 2 - 2 * cm, lead=11.2)
    c.setFillColor(AZ); c.setFont("Helvetica-Bold", 13); c.drawString(W / 2 + 0.3 * cm, y, "Novedades de la versión 1.6")
    yn = y - 0.6 * cm
    for e in NOV:
        yn = txt(W / 2 + 0.5 * cm, yn, "•  " + e, "Helvetica", 9.2, VE, w=W / 2 - 2.3 * cm, lead=11.2)
    y = min(yy, yn) - 0.7 * cm
    c.setFillColor(AZ); c.setFont("Helvetica-Bold", 13); c.drawString(1.5 * cm, y, "Empiece en 3 pasos")
    y -= 0.5 * cm
    for i, p in enumerate(PASOS, 1):
        c.setFillColor(VE); c.circle(2.0 * cm, y - 0.28 * cm, 0.4 * cm, fill=1, stroke=0)
        txt(1.87 * cm, y - 0.42 * cm, str(i), "Helvetica-Bold", 10, colors.white)
        txt(2.8 * cm, y - 0.4 * cm, p, "Helvetica", 9.6)
        y -= 1.0 * cm
    c.setFillColor(VE); c.roundRect(1.5 * cm, 1.6 * cm, W - 3 * cm, 1.9 * cm, 8, fill=1, stroke=0)
    txt(2.1 * cm, 3.0 * cm, "Descarga rápida del instalador, manuales y videos de capacitación", "Helvetica-Bold", 10.5, colors.white)
    txt(2.1 * cm, 2.4 * cm, LINK, "Helvetica", 9.5, colors.white)
    txt(2.1 * cm, 1.95 * cm, "Requisitos: Windows 10/11 de 64 bits · 4 GB de memoria · licencia por equipo (15 días de prueba incluidos).", "Helvetica", 8, colors.white)
    c.setFont("Helvetica", 7.5); c.setFillColor(colors.grey); c.drawCentredString(W / 2, 1.0 * cm, "JB Reportes SIGEP · Página 2 de 2")
    c.save()


def word():
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor
    d = Document()
    s = d.sections[0]; s.page_width, s.page_height = Cm(21.0), Cm(29.7); s.left_margin = s.right_margin = Cm(1.6); s.top_margin = s.bottom_margin = Cm(1.4)
    AZ, VE = RGBColor(0x14, 0x30, 0x5A), RGBColor(0x16, 0x7A, 0x3E)

    def shade(cell, col):
        tcPr = cell._tc.get_or_add_tcPr(); sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:fill"), col); tcPr.append(sh)

    def par(cell_or_doc, t, size=10, bold=False, col=None, italic=False, align=None):
        p = cell_or_doc.add_paragraph() if hasattr(cell_or_doc, "add_paragraph") else cell_or_doc
        r = p.add_run(t); r.font.size = Pt(size); r.bold = bold; r.italic = italic
        if col is not None:
            r.font.color.rgb = col
        if align:
            p.alignment = align
        p.paragraph_format.space_after = Pt(3)
        return p
    ban = d.add_table(rows=1, cols=2); ban.autofit = False
    a, b = ban.rows[0].cells; a.width = Cm(3.6); b.width = Cm(14.2)
    for cc in (a, b):
        shade(cc, "14305A")
    a.paragraphs[0].add_run().add_picture(str(ROOT / "assets" / "jb_icon.png"), width=Cm(2.8))
    b.paragraphs[0].text = ""
    par(b.paragraphs[0], "JB Reportes SIGEP", 28, True, RGBColor(255, 255, 255))
    par(b, LEMA, 12.5, italic=True, col=RGBColor(255, 255, 255))
    par(b, f"Versión {APP_VERSION} · Windows · funciona sin conexión", 9.5, col=RGBColor(0xBF, 0xD3, 0xEA))
    par(d, "", 4)
    par(d, "Convierta los reportes del SIGEP en información para decidir", 15, True, AZ)
    par(d, "Consolida los Reportes 1, 7, 8, 9 y 10, los limpia, los relaciona por C-31 y entrega tablas planas e informes ejecutivos con análisis, conclusión y recomendación: "
           "lo que hoy toma días, en minutos y sin errores de transcripción.", 10.5)
    par(d, "Ventajas", 13, True, VE)
    t = d.add_table(rows=(len(VENTAJAS) + 1) // 2, cols=2); t.autofit = False
    for i, (ti, de) in enumerate(VENTAJAS):
        cell = t.rows[i // 2].cells[i % 2]; cell.width = Cm(8.9); shade(cell, "EAF0F6")
        cell.paragraphs[0].text = ""
        par(cell.paragraphs[0], f"{i + 1}. {ti}", 9.6, True, AZ); par(cell, de, 8.6)
    par(d, "", 4)
    par(d, "Capturas del producto", 13, True, VE)
    t = d.add_table(rows=1, cols=3)
    for cell, nm in zip(t.rows[0].cells, ("r02_resumen.png", "p02_mensual.png", "p03_matriz.png")):
        cell.paragraphs[0].add_run().add_picture(str(IMG / nm), width=Cm(5.6))
    par(d, "Informe de ejecución · Informe de planillas · Mapa de calor por beneficiario y mes", 8, italic=True)
    par(d, "¿Qué entrega?", 13, True, VE)
    for e in ENTREGA:
        d.add_paragraph(e, style="List Bullet").runs[0].font.size = Pt(10)
    par(d, "Novedades de la versión 1.6", 13, True, VE)
    for e in NOV:
        d.add_paragraph(e, style="List Bullet").runs[0].font.size = Pt(10)
    par(d, "Empiece en 3 pasos", 13, True, VE)
    for e in PASOS:
        d.add_paragraph(e, style="List Number").runs[0].font.size = Pt(10)
    t = d.add_table(rows=1, cols=1); c0 = t.rows[0].cells[0]; shade(c0, "167A3E"); c0.paragraphs[0].text = ""
    par(c0.paragraphs[0], "Descarga rápida del instalador, manuales y videos de capacitación", 11, True, RGBColor(255, 255, 255))
    par(c0, LINK, 10, col=RGBColor(255, 255, 255))
    par(c0, "Requisitos: Windows 10/11 de 64 bits · 4 GB de memoria · licencia por equipo (15 días de prueba incluidos).", 8.5, col=RGBColor(255, 255, 255))
    d.save(DOCS / "Folleto_JB_Reportes_SIGEP.docx")


if __name__ == "__main__":
    pdf(); word()
    print("Folleto generado en", DOCS)
