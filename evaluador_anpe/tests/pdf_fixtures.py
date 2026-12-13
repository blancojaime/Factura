"""Genera PDF de prueba (DBC y propuestas) con reportlab."""
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ST = getSampleStyleSheet()


def _tabla(filas, anchos=None):
    t = Table(filas, colWidths=anchos)
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.black), ("FONTSIZE", (0, 0), (-1, -1), 8)]))
    return t


def make_dbc(ruta):
    d = SimpleDocTemplate(str(ruta), pagesize=letter)
    s = []
    P = lambda t, st="BodyText": s.append(Paragraph(t, ST[st]))
    P("DOCUMENTO BASE DE CONTRATACIÓN - ANPE", "Title")
    P("ÍNDICE: PARTE I - PARTE II - PARTE III")
    s.append(PageBreak())
    P("PARTE I INFORMACIÓN GENERAL DE LA CONTRATACIÓN", "Heading2")
    P("Entidad Convocante: Gobierno Autónomo Municipal de Prueba")
    P("Código Único de Contrataciones Estatales (CUCE): 24-0123-00-1234567-1-1")
    P("Objeto de la contratación: Adquisición de equipos de computación para la entidad")
    P("Modalidad: Apoyo Nacional a la Producción y Empleo - ANPE. Adquisición de Bienes")
    P("Método de Selección y Adjudicación: Precio Evaluado Más Bajo")
    P("Forma de Adjudicación: Por el Total")
    P("Precio Referencial: Bs. 150.000,00 (Ciento cincuenta mil 00/100 bolivianos)")
    P("Plazo de entrega: 30 días calendario")
    P("Inspección previa 05/03/2026 10:00. Reunión de aclaración 06/03/2026 15:00. Presentación de propuestas 20/03/2026 09:00")
    s.append(PageBreak())
    P("PARTE II ESPECIFICACIONES TÉCNICAS Y CONDICIONES REQUERIDAS", "Heading2")
    s.append(_tabla([["Ítem", "Descripción", "Cantidad", "Unidad"],
                     ["1", "Computadora portátil con procesador de 8 núcleos y memoria RAM mínimo 16 GB", "10", "pza"],
                     ["2", "Disco de estado sólido de capacidad mínima 512 GB", "10", "pza"],
                     ["3", "Garantía del fabricante mínimo 24 meses", "10", "pza"],
                     ["4", "Pantalla de 14 pulgadas con resolución Full HD", "10", "pza"]]))
    s.append(PageBreak())
    P("PARTE III ANEXOS", "Heading2")
    P("FORMULARIO C-2 CONDICIONES ADICIONALES", "Heading3")
    P("Garantía adicional del fabricante por 12 meses más (hasta 20 puntos)")
    P("Capacitación al personal de la entidad (hasta 15 puntos)")
    d.build(s)


def make_propuesta(ruta, nombre="TECNOLOGÍA ANDINA S.R.L.", ram="32 GB", ssd="1 TB", garantia="36 meses", total="140.000,00",
                   literal="Ciento cuarenta mil 00/100", nit="1023456022"):
    d = SimpleDocTemplate(str(ruta), pagesize=letter)
    s = []
    P = lambda t, st="BodyText": s.append(Paragraph(t, ST[st]))
    P("FORMULARIO A-1 PRESENTACIÓN DE PROPUESTA Y DECLARACIÓN JURADA", "Heading2")
    P(f"Razón social: {nombre}")
    P(f"NIT: {nit}. Persona jurídica.")
    P("Declaro bajo juramento cumplir con lo establecido en el DBC.")
    s.append(PageBreak())
    P("FORMULARIO A-2a IDENTIFICACIÓN DEL PROPONENTE", "Heading2")
    P(f"Razón social: {nombre}")
    s.append(PageBreak())
    P("REPORTE ELECTRÓNICO DE PRECIOS", "Heading2")
    valor = float(total.replace(".", "").replace(",", "."))
    pu = f"{valor / 10:,.2f}".replace(",", "§").replace(".", ",").replace("§", ".")
    s.append(_tabla([["Descripción", "Cantidad", "Precio unitario", "Total"],
                     ["Computadora portátil", "10", pu, total]]))
    P(f"Monto total de la propuesta: Bs. {total}")
    P(f"Son: {literal} Bolivianos")
    s.append(PageBreak())
    P("FORMULARIO C-1 ESPECIFICACIONES TÉCNICAS PROPUESTAS", "Heading2")
    P(f"Computadora portátil con procesador de 8 núcleos y memoria RAM de {ram}.")
    P(f"Disco de estado sólido de capacidad {ssd}.")
    P(f"Garantía del fabricante de {garantia}.")
    P("Pantalla de 14 pulgadas con resolución Full HD.")
    d.build(s)
