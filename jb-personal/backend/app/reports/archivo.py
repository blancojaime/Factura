"""Reportes del archivo de personal: ficha individual (PDF y Word), informe institucional (Word) y matriz (Excel)."""
from __future__ import annotations

import io
from datetime import date, datetime
from xml.sax.saxutils import escape

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from ..models import DocRequisito, Empleado, Entidad
from ..services import archivo as svc
from ..services.consultas import MESES

TINTA = colors.HexColor("#8A3B12")
ETQ = {"ENTREGADO": "Entregado", "FALTANTE": "FALTANTE", "VENCIDO": "VENCIDO", "POR_VENCER": "Por vencer", "NO_APLICA": "No aplica"}
COLOR = {"ENTREGADO": "E3F4E6", "POR_VENCER": "FFF0CC", "FALTANTE": "F8D7D4", "VENCIDO": "FBDCC6", "NO_APLICA": "ECECEC"}
TXT = {"ENTREGADO": colors.HexColor("#1F6B33"), "POR_VENCER": colors.HexColor("#8A5A00"), "FALTANTE": colors.HexColor("#B3261E"), "VENCIDO": colors.HexColor("#B04A12"),
       "NO_APLICA": colors.HexColor("#666666")}


def _fd(s):
    return f"{date.fromisoformat(s):%d/%m/%Y}" if s else ""


def _datos(db: Session, e: Empleado):
    f = svc.ficha(db, e)
    c = max(e.contratos, key=lambda x: x.fecha_inicio) if e.contratos else None
    base = [("Nombre", e.nombre_completo), ("C.I.", e.ci_completo), ("Cargo", e.cargo or "—"), ("Unidad", e.unidad.nombre if e.unidad else "—"),
            ("Categoría", f["categoria_nombre"]), ("Fecha de ingreso", f"{c.fecha_inicio:%d/%m/%Y}" if c else "—"),
            ("Contrato / documento", (c.nro_documento or "—") if c else "Sin contrato registrado"), ("Código de reloj", e.codigo)]
    return f, base


def ficha_pdf(db: Session, e: Empleado) -> bytes:
    ent = db.get(Entidad, 1)
    f, base = _datos(db, e)
    r = f["resumen"]
    buf = io.BytesIO()
    W, _ = LETTER
    st = lambda n, **k: ParagraphStyle(n, fontName=k.pop("fontName", "Helvetica"), **k)  # noqa: E731
    cel = st("c", fontSize=8, leading=10)
    doc = SimpleDocTemplate(buf, pagesize=LETTER, leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.4 * cm, bottomMargin=1.6 * cm, title=f"Archivo de personal — {e.nombre_completo}")

    def pie(canv, d):
        canv.saveState()
        canv.setFont("Helvetica", 7.5)
        canv.setFillColor(colors.HexColor("#6B5A4B"))
        canv.drawString(1.6 * cm, 1.0 * cm, f"{ent.nombre} · Control de documentos del personal · {datetime.now():%d/%m/%Y %H:%M}")
        canv.drawRightString(W - 1.6 * cm, 1.0 * cm, f"Página {d.page}")
        canv.restoreState()
    el = [Paragraph(f"<b>{escape(ent.nombre.upper())}</b>", st("a", fontSize=11, leading=14, alignment=TA_CENTER, textColor=TINTA)),
          Paragraph("UNIDAD DE RECURSOS HUMANOS — ARCHIVO DE PERSONAL", st("b", fontSize=8.5, leading=11, alignment=TA_CENTER)),
          Spacer(1, 4), Paragraph("<b>CONTROL INDIVIDUAL DE DOCUMENTOS ENTREGADOS Y FALTANTES</b>", st("t", fontSize=12.5, leading=16, alignment=TA_CENTER)), Spacer(1, 8)]
    datos = Table([[Paragraph(f"<b>{k}</b>", cel), Paragraph(escape(str(v)), cel)] for k, v in base[:4]] , colWidths=[3 * cm, 5.6 * cm])
    datos2 = Table([[Paragraph(f"<b>{k}</b>", cel), Paragraph(escape(str(v)), cel)] for k, v in base[4:]], colWidths=[3.4 * cm, 5.2 * cm])
    for t in (datos, datos2):
        t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#CDB8A0")), ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#FBEFE0")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    el += [Table([[datos, datos2]], colWidths=[9 * cm, 9 * cm]), Spacer(1, 8)]
    estado_txt = "COMPLETO" if r["completo"] else "INCOMPLETO"
    res = Table([[Paragraph(f"<b>Obligatorios</b><br/>{r['total']}", st("x", fontSize=8.5, leading=11, alignment=TA_CENTER)), Paragraph(f"<b>Entregados</b><br/>{r['entregados']}", st("x", fontSize=8.5, leading=11, alignment=TA_CENTER)),
                  Paragraph(f"<b>Faltantes</b><br/>{r['faltantes']}", st("x", fontSize=8.5, leading=11, alignment=TA_CENTER)), Paragraph(f"<b>Vencidos</b><br/>{r['vencidos']}", st("x", fontSize=8.5, leading=11, alignment=TA_CENTER)),
                  Paragraph(f"<b>Completitud</b><br/>{r['porcentaje']}%", st("x", fontSize=8.5, leading=11, alignment=TA_CENTER)), Paragraph(f"<b>Estado del archivo</b><br/>{estado_txt}", st("x", fontSize=8.5, leading=11, alignment=TA_CENTER))]],
                colWidths=[3 * cm] * 6)
    res.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.7, TINTA), ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#E3D3BF")), ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FFF7EC")),
                             ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    el += [res, Spacer(1, 8)]
    filas = [[Paragraph(f"<b>{h}</b>", st("h", fontSize=8, leading=10, textColor=colors.white, alignment=TA_CENTER)) for h in ("N°", "Documento", "Oblig.", "Estado", "Entrega", "Folio", "Vence", "Copia digital", "Observación")]]
    estilos = []
    for i, d in enumerate(f["documentos"], 1):
        obs = d["observacion"] + (f" (en el sistema: {', '.join(d['en_sistema'])})" if d["en_sistema"] else "")
        filas.append([Paragraph(str(i), st("n", fontSize=8, alignment=TA_CENTER)), Paragraph(escape(d["nombre"]), cel), Paragraph("Sí" if d["obligatorio"] else "No", st("n", fontSize=8, alignment=TA_CENTER)),
                      Paragraph(f"<b>{ETQ[d['estado']]}</b>", st("e", fontSize=8, leading=10, alignment=TA_CENTER, textColor=TXT[d["estado"]])), Paragraph(_fd(d["fecha_entrega"]), st("n", fontSize=8, alignment=TA_CENTER)),
                      Paragraph(escape(d["folio"]), st("n", fontSize=8, alignment=TA_CENTER)), Paragraph(_fd(d["vence"]), st("n", fontSize=8, alignment=TA_CENTER)),
                      Paragraph("Sí" if d["tiene_archivo"] else ("Físico" if d["estado"] == "ENTREGADO" else "—"), st("n", fontSize=8, alignment=TA_CENTER)), Paragraph(escape(obs), cel)])
        estilos.append(("BACKGROUND", (3, i), (3, i), colors.HexColor("#" + COLOR[d["estado"]])))
    t = Table(filas, colWidths=[0.8 * cm, 6 * cm, 1.1 * cm, 2 * cm, 1.8 * cm, 1.3 * cm, 1.8 * cm, 1.5 * cm, 4 * cm], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), TINTA), ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#CDB8A0")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")] + estilos))
    el += [t, Spacer(1, 8)]
    falt = [d for d in f["documentos"] if d["estado"] in ("FALTANTE", "VENCIDO")]
    el.append(Paragraph("<b>DOCUMENTOS FALTANTES O VENCIDOS</b>", st("fh", fontSize=9.5, leading=12, textColor=TINTA)))
    for d in falt or [None]:
        el.append(Paragraph("• " + (f"{escape(d['nombre'])} — <b>{ETQ[d['estado']]}</b>{' (obligatorio)' if d['obligatorio'] else ' (opcional)'}" if d else "Ninguno: el archivo está completo."), st("fi", fontSize=8.5, leading=11, leftIndent=10, firstLineIndent=-8)))
    if not f["con_contrato"]:
        el.append(Paragraph("<i>Nota: el servidor no tiene contrato registrado; se aplican los requisitos de personal con ítem.</i>", st("nt", fontSize=8, leading=10)))
    el += [Spacer(1, 34), Table([[Paragraph("____________________________<br/><b>Responsable de Archivo / RR.HH.</b>", st("f", fontSize=8.5, leading=11, alignment=TA_CENTER)),
                                   Paragraph(f"____________________________<br/><b>{escape(e.nombre_completo)}</b><br/>Conformidad del servidor", st("f", fontSize=8.5, leading=11, alignment=TA_CENTER))]], colWidths=[9 * cm, 9 * cm])]
    doc.build(el, onFirstPage=pie, onLaterPages=pie)
    return buf.getvalue()


# ----------------------------------------------------------------------------- Word
def _sombra(cell, hex_):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), hex_)
    tcPr.append(sh)


def _celda(cell, texto, negrita=False, size=8.5, color=None, centro=False, fondo=None):
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    if centro:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(str(texto))
    r.bold, r.font.size = negrita, Pt(size)
    if color:
        r.font.color.rgb = RGBColor.from_string(color)
    if fondo:
        _sombra(cell, fondo)


def _doc_base(ent: Entidad, titulo: str, subtitulo: str, apaisado=False):
    d = docx.Document()
    s = d.sections[0]
    s.page_width, s.page_height = (Cm(27.94), Cm(21.59)) if apaisado else (Cm(21.59), Cm(27.94))
    s.left_margin = s.right_margin = Cm(2.0)
    s.top_margin = s.bottom_margin = Cm(1.8)
    d.styles["Normal"].font.name, d.styles["Normal"].font.size = "Calibri", Pt(10.5)
    marron = RGBColor(0x8A, 0x3B, 0x12)
    for texto, sz, col, neg in ((ent.nombre.upper(), 13, marron, True), (subtitulo, 9.5, None, False), (titulo, 14, None, True)):
        p = d.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(texto)
        r.bold, r.font.size = neg, Pt(sz)
        if col:
            r.font.color.rgb = col
    fp = s.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fp.add_run(f"{ent.nombre} · Archivo de personal · {datetime.now():%d/%m/%Y}").font.size = Pt(8)
    return d


def _tabla(d, cab, filas, anchos=None, size=8.5, colores=None):
    t = d.add_table(rows=1, cols=len(cab))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(cab):
        _celda(t.rows[0].cells[i], h, True, size, "FFFFFF", True, "8A3B12")
    for k, f in enumerate(filas):
        cells = t.add_row().cells
        for i, v in enumerate(f):
            fondo = (colores or {}).get((k, i))
            _celda(cells[i], v, False, size, None, i == 0 and len(str(v)) <= 3, fondo)
    if anchos:
        t.autofit = False
        for row in t.rows:
            for i, w in enumerate(anchos):
                row.cells[i].width = Cm(w)
    return t


def ficha_docx(db: Session, e: Empleado) -> bytes:
    ent = db.get(Entidad, 1)
    f, base = _datos(db, e)
    r = f["resumen"]
    d = _doc_base(ent, "CONTROL INDIVIDUAL DE DOCUMENTOS ENTREGADOS Y FALTANTES", "UNIDAD DE RECURSOS HUMANOS — ARCHIVO DE PERSONAL")
    t = d.add_table(rows=4, cols=4)
    t.style = "Table Grid"
    for i in range(4):
        for j in (0, 1):
            k, v = base[i + 4 * j]
            _celda(t.rows[i].cells[2 * j], k, True, 9, None, False, "FBEFE0")
            _celda(t.rows[i].cells[2 * j + 1], v, False, 9)
    d.add_paragraph()
    p = d.add_paragraph()
    p.add_run(f"Obligatorios: {r['total']} · Entregados: {r['entregados']} · Faltantes: {r['faltantes']} · Vencidos: {r['vencidos']} · Completitud: {r['porcentaje']}% · "
              f"Estado del archivo: {'COMPLETO' if r['completo'] else 'INCOMPLETO'}").bold = True
    filas, col = [], {}
    for i, x in enumerate(f["documentos"]):
        filas.append([i + 1, x["nombre"], "Sí" if x["obligatorio"] else "No", ETQ[x["estado"]], _fd(x["fecha_entrega"]), x["folio"], _fd(x["vence"]),
                      "Sí" if x["tiene_archivo"] else ("Físico" if x["estado"] == "ENTREGADO" else "—"), x["observacion"] + (f" (en el sistema: {', '.join(x['en_sistema'])})" if x["en_sistema"] else "")])
        col[(i, 3)] = COLOR[x["estado"]]
    _tabla(d, ["N°", "Documento", "Oblig.", "Estado", "Entrega", "Folio", "Vence", "Copia digital", "Observación"], filas, [0.8, 5.2, 1.1, 1.9, 1.8, 1.2, 1.8, 1.5, 3.2], 8, col)
    d.add_paragraph()
    h = d.add_paragraph()
    h.add_run("DOCUMENTOS FALTANTES O VENCIDOS").bold = True
    falt = [x for x in f["documentos"] if x["estado"] in ("FALTANTE", "VENCIDO")]
    for x in falt or [None]:
        d.add_paragraph((f"{x['nombre']} — {ETQ[x['estado']]} ({'obligatorio' if x['obligatorio'] else 'opcional'})" if x else "Ninguno: el archivo está completo."), style="List Bullet")
    d.add_paragraph()
    sig = d.add_table(rows=1, cols=2)
    for c_, txt in zip(sig.rows[0].cells, ("\n\n____________________________\nResponsable de Archivo / RR.HH.", f"\n\n____________________________\n{e.nombre_completo}\nConformidad del servidor")):
        c_.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        c_.paragraphs[0].add_run(txt).font.size = Pt(9)
    out = io.BytesIO()
    d.save(out)
    return out.getvalue()


def informe_docx(db: Session, cite: str = "") -> bytes:
    ent = db.get(Entidad, 1)
    est = svc.estadisticas(db)
    hoy = date.today()
    pers = est["personas"]
    n = len(pers)
    completos = sum(1 for p in pers if p["completo"])
    tot = sum(p["total"] for p in pers)
    ent_ = sum(p["entregados"] for p in pers)
    falt = sum(p["faltantes"] for p in pers)
    venc = sum(p["vencidos"] for p in pers)
    pct = round(100 * ent_ / tot, 1) if tot else 100.0
    d = _doc_base(ent, "INFORME TÉCNICO DEL ESTADO DEL ARCHIVO DEL PERSONAL", "UNIDAD DE RECURSOS HUMANOS", apaisado=False)
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(f"CITE: {cite or 'S/N (por asignar)'}")
    r.bold, r.font.color.rgb = True, RGBColor(0x8A, 0x3B, 0x12)
    meta = d.add_table(rows=4, cols=2)
    meta.style = "Table Grid"
    for i, (k, v) in enumerate((("A:", f"{ent.aprobador_nombre or '[Nombre completo]'} — {ent.aprobador_cargo}"), ("DE:", f"{ent.rrhh_nombre or '[Nombre completo]'} — {ent.rrhh_cargo}"),
                                ("REF.:", "ESTADO DEL ARCHIVO DEL PERSONAL: DOCUMENTOS ENTREGADOS Y FALTANTES"), ("FECHA:", f"{ent.ciudad + ', ' if ent.ciudad else ''}{hoy.day} de {MESES[hoy.month - 1]} de {hoy.year}"))):
        _celda(meta.rows[i].cells[0], k, True, 9.5, None, False, "FBEFE0")
        _celda(meta.rows[i].cells[1], v, False, 9.5)
    meta.columns[0].width = Cm(2.5)

    def h(t_):
        q = d.add_paragraph()
        q.paragraph_format.space_before = Pt(10)
        rr = q.add_run(t_)
        rr.bold, rr.font.size, rr.font.color.rgb = True, Pt(11.5), RGBColor(0x8A, 0x3B, 0x12)

    def par(t_):
        q = d.add_paragraph(t_)
        q.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    h("1. ANTECEDENTES Y OBJETO")
    par(f"En cumplimiento de las atribuciones de la Unidad de Recursos Humanos sobre el Subsistema de Registro del Sistema de Administración de Personal (Ley N° 1178 y D.S. N° 26115), "
        f"se presenta el estado del archivo de documentación del personal del {ent.nombre} al {hoy:%d/%m/%Y}, con el detalle de los documentos entregados y faltantes de "
        f"{n} servidores públicos (personal con ítem, eventual y consultores individuales de línea), según la lista de requisitos vigente.")
    h("2. RESUMEN EJECUTIVO")
    par(f"De {n} servidores, {completos} ({round(100 * completos / n, 1) if n else 100}%) tienen su archivo completo y {n - completos} presentan documentos faltantes o vencidos. "
        f"Se verificaron {tot} documentos obligatorios: {ent_} entregados ({pct}%), {falt} faltantes y {venc} vencidos.")
    filas = [[c["nombre"], c["personas"], c["completos"], f"{round(100 * c['entregados'] / c['total'], 1) if c['total'] else 100}%", c["entregados"], c["faltantes"], c["vencidos"]] for c in est["por_categoria"].values()]
    if filas:
        _tabla(d, ["Categoría", "Servidores", "Con archivo completo", "% completitud", "Entregados", "Faltantes", "Vencidos"], filas, [5.2, 1.9, 2.4, 2.1, 1.9, 1.8, 1.7])
    h("3. DOCUMENTOS CON MAYOR NÚMERO DE FALTANTES")
    top = [x for x in est["por_documento"] if x["faltantes"] + x["vencidos"] > 0][:10]
    if top:
        _tabla(d, ["Documento", "Aplica a", "Entregado", "Faltante", "Vencido", "% de cumplimiento"], [[x["nombre"], x["aplica"], x["entregados"], x["faltantes"], x["vencidos"],
               f"{round(100 * x['entregados'] / x['aplica'], 1)}%"] for x in top], [7.2, 1.6, 2, 1.8, 1.7, 2.7])
    else:
        par("No existen documentos obligatorios faltantes.")
    h("4. DETALLE DE PERSONAL CON DOCUMENTACIÓN INCOMPLETA")
    inc = [x for x in pers if not x["completo"]]
    if inc:
        filas = []
        for x in sorted(inc, key=lambda z: (z["porcentaje"], z["nombre"])):
            e = db.get(Empleado, x["empleado_id"])
            f = svc.ficha(db, e)
            lista = "; ".join(f"{y['nombre']}{' (vencido)' if y['estado'] == 'VENCIDO' else ''}" for y in f["documentos"] if y["obligatorio"] and y["estado"] in ("FALTANTE", "VENCIDO"))
            filas.append([x["nombre"], x["cargo"], x["categoria_nombre"], f"{x['entregados']}/{x['total']} ({x['porcentaje']}%)", lista])
        _tabla(d, ["Servidor", "Cargo", "Categoría", "Entregados", "Documentos faltantes / vencidos"], filas, [3.6, 3.0, 2.4, 2.2, 6.0], 8)
    else:
        par("Todo el personal tiene su archivo completo.")
    h("5. DOCUMENTOS POR VENCER")
    pv = []
    for x in pers:
        e = db.get(Empleado, x["empleado_id"])
        for y in svc.ficha(db, e)["documentos"]:
            if y["estado"] == "POR_VENCER":
                pv.append([x["nombre"], y["nombre"], _fd(y["vence"])])
    if pv:
        _tabla(d, ["Servidor", "Documento", "Vence"], pv, [5.5, 8, 2.5])
    else:
        par(f"No hay documentos que venzan en los próximos {svc.POR_VENCER_DIAS} días.")
    h("6. CONCLUSIONES Y RECOMENDACIONES")
    for t_ in (f"El archivo del personal presenta un cumplimiento documental del {pct}% sobre los documentos obligatorios.",
               f"Se recomienda requerir a los {n - completos} servidores con documentación incompleta la regularización de los documentos faltantes y vencidos detallados en el numeral 4, "
               "otorgando un plazo prudencial y dejando constancia por escrito." if n - completos else "No se requieren acciones de regularización documental en esta oportunidad.",
               "Se recomienda priorizar los documentos con mayor número de faltantes (numeral 3) y programar la renovación de los que tienen vigencia.",
               "Se sugiere archivar el presente informe y las fichas individuales en el file personal de cada servidor (Subsistema de Registro, D.S. N° 26115)."):
        d.add_paragraph(t_, style="List Bullet")
    d.add_paragraph("\nEs cuanto tengo a bien informar a su autoridad para los fines administrativos consiguientes.")
    sig = d.add_table(rows=1, cols=2)
    for c_, txt in zip(sig.rows[0].cells, (f"\n\n____________________________\nElaborado por:\n{ent.rrhh_nombre or '[Nombre completo]'}\n{ent.rrhh_cargo}", f"\n\n____________________________\nVisto Bueno:\n{ent.aprobador_nombre or '[Nombre completo]'}\n{ent.aprobador_cargo}")):
        c_.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        c_.paragraphs[0].add_run(txt).font.size = Pt(9)
    out = io.BytesIO()
    d.save(out)
    return out.getvalue()


def matriz_xlsx(db: Session) -> bytes:
    ent = db.get(Entidad, 1)
    reqs = db.query(DocRequisito).filter(DocRequisito.activo == True).order_by(DocRequisito.orden, DocRequisito.id).all()  # noqa: E712
    wb = Workbook()
    ws = wb.active
    ws.title = "Archivo de personal"
    ws["A1"] = f"{ent.nombre.upper()} — MATRIZ DE DOCUMENTOS DEL PERSONAL ({date.today():%d/%m/%Y})"
    ws["A1"].font = Font(bold=True, size=12, color="8A3B12")
    cab = ["N°", "C.I.", "Servidor", "Cargo", "Categoría", "Entregados", "Obligatorios", "% completitud", "Estado"] + [r.nombre for r in reqs]
    ws.append([])
    ws.append(cab)
    thin = Side(style="thin", color="B8A890")
    for i, c in enumerate(ws[3], 1):
        c.font, c.fill = Font(bold=True, color="FFFFFF", size=8), PatternFill("solid", fgColor="8A3B12")
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = Border(left=thin, right=thin, top=thin, bottom=thin)
    ws.row_dimensions[3].height = 78
    simb = {"ENTREGADO": "✔", "POR_VENCER": "⚠", "FALTANTE": "✘", "VENCIDO": "VENC.", "NO_APLICA": "N/A"}
    for n, e in enumerate(db.query(Empleado).order_by(Empleado.apellidos, Empleado.nombres).all(), 1):
        f = svc.ficha(db, e)
        por = {x["requisito_id"]: x["estado"] for x in f["documentos"]}
        r_ = f["resumen"]
        fila = [n, e.ci_completo, e.nombre_completo, e.cargo, f["categoria_nombre"], r_["entregados"], r_["total"], r_["porcentaje"] / 100, "COMPLETO" if r_["completo"] else "INCOMPLETO"] + \
               [simb[por[r.id]] if r.id in por else "—" for r in reqs]
        ws.append(fila)
        row = ws.max_row
        ws.cell(row, 8).number_format = "0.0%"
        ws.cell(row, 9).fill = PatternFill("solid", fgColor="E3F4E6" if r_["completo"] else "F8D7D4")
        for j, r in enumerate(reqs):
            c = ws.cell(row, 10 + j)
            c.alignment = Alignment(horizontal="center")
            if r.id in por:
                c.fill = PatternFill("solid", fgColor=COLOR[por[r.id]])
        for c in ws[row]:
            c.border = Border(left=thin, right=thin, top=thin, bottom=thin)
            c.font = Font(size=8.5)
    for i, w in enumerate([5, 13, 30, 30, 22, 10, 11, 11, 13] + [11] * len(reqs), 1):
        ws.column_dimensions[L(i)].width = w
    ws.freeze_panes = "D4"
    ws.append([])
    ws.append(["Leyenda: ✔ entregado · ⚠ por vencer · ✘ faltante · VENC. vencido · N/A no aplica · — no corresponde a la categoría del servidor"])
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()
