"""Reporte PDF: resumen de contratos y adendas elaborados, para la revisión de la Unidad Jurídica."""
from __future__ import annotations

import io
import json
from collections import Counter, defaultdict
from datetime import date, datetime
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import LEGAL, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import ContratoDoc, ContratoModelo, Entidad
from ..services.contratos import MODALIDADES, bs, estado_vigencia, fin_vigente, get_config

TINTA = colors.HexColor("#8A3B12")
CREMA = colors.HexColor("#FFF7EC")
MOD = {"EVENTUAL": "Eventual", "CONSULTOR_LINEA": "Consultor en línea"}
EST = {"BORRADOR": "Borrador", "EMITIDO": "Emitido", "ANULADO": "Anulado"}


def _plazo(c) -> str:
    return f"{c.plazo_valor} {'mes' if c.plazo_valor == 1 else 'meses'}" if c.plazo_unidad == "MESES" else f"{c.plazo_valor} d."


def reunir(db: Session, gestion: int | None = None, modalidad: str = "", estado: str = "") -> list[ContratoDoc]:
    q = select(ContratoDoc).order_by(ContratoDoc.empleado_id, ContratoDoc.fecha_inicio, ContratoDoc.id)
    docs = db.execute(q).scalars().unique().all()
    out = []
    for c in docs:
        g = c.gestion or c.fecha_suscripcion.year
        if gestion and g != gestion:
            continue
        if modalidad and c.modalidad != modalidad:
            continue
        if estado and c.estado != estado:
            continue
        out.append(c)
    # principal seguido de sus adendas
    por_padre = defaultdict(list)
    for c in out:
        if c.tipo == "ADENDA":
            por_padre[c.principal_id].append(c)
    ordenados = []
    for c in sorted((x for x in out if x.tipo == "PRINCIPAL"), key=lambda x: (x.gestion or 9999, x.serie or "~", x.correlativo or 10 ** 9, x.fecha_inicio, x.id)):
        ordenados.append(c)
        ordenados += sorted(por_padre.pop(c.id, []), key=lambda a: (a.nro_adenda or 99, a.id))
    for resto in por_padre.values():                 # adendas cuyo principal quedó fuera del filtro
        ordenados += resto
    return ordenados


def pdf(db: Session, gestion: int | None = None, modalidad: str = "", estado: str = "") -> bytes:
    ent = db.get(Entidad, 1)
    docs = reunir(db, gestion, modalidad, estado)
    cfg = get_config(db)
    hoy = date.today()
    buf = io.BytesIO()
    W, H = landscape(LEGAL)
    st = lambda n, **k: ParagraphStyle(n, fontName=k.pop("fontName", "Helvetica"), **k)  # noqa: E731
    cel = st("c", fontSize=7.3, leading=9)
    celc = st("cc", fontSize=7.3, leading=9, alignment=TA_CENTER)

    def pie(canv, d):
        canv.saveState()
        canv.setFont("Helvetica", 7.5)
        canv.setFillColor(colors.HexColor("#6B5A4B"))
        canv.drawString(1.5 * cm, 1.0 * cm, f"{ent.nombre} · Resumen de contratos y adendas · generado el {datetime.now():%d/%m/%Y %H:%M}")
        canv.drawRightString(W - 1.5 * cm, 1.0 * cm, f"Página {d.page}")
        canv.restoreState()

    doc = SimpleDocTemplate(buf, pagesize=(W, H), leftMargin=1.5 * cm, rightMargin=1.5 * cm, topMargin=1.3 * cm, bottomMargin=1.6 * cm,
                            title="Resumen de contratos y adendas", author=ent.nombre)
    el = [Paragraph(f"<b>{escape(ent.nombre.upper())}</b>", st("t0", fontSize=12, leading=15, alignment=TA_CENTER, textColor=TINTA)),
          Paragraph("<b>RESUMEN DE CONTRATOS Y ADENDAS ELABORADOS</b>", st("t1", fontSize=13, leading=17, alignment=TA_CENTER)),
          Paragraph("Para revisión de la Unidad Jurídica de los modelos de contrato y adenda", st("t2", fontSize=9, leading=12, alignment=TA_CENTER, textColor=colors.HexColor("#555555")))]
    filtros = [f"Gestión: {gestion}" if gestion else "Todas las gestiones", f"Modalidad: {MOD.get(modalidad, 'todas')}", f"Estado: {EST.get(estado, 'todos')}"]
    el += [Spacer(1, 4), Paragraph(" · ".join(filtros) + f" · Fecha de emisión: {hoy:%d/%m/%Y}", st("t3", fontSize=8.5, leading=11, alignment=TA_CENTER)), Spacer(1, 8)]

    # ---- resumen
    n_p = sum(1 for c in docs if c.tipo == "PRINCIPAL")
    n_a = sum(1 for c in docs if c.tipo == "ADENDA")
    ce = Counter(c.estado for c in docs)
    mens = sum((c.monto for c in docs if c.tipo == "PRINCIPAL" and c.estado == "EMITIDO"), 0)
    res = Table([[Paragraph(f"<b>Documentos</b><br/>{len(docs)}", celc), Paragraph(f"<b>Contratos principales</b><br/>{n_p}", celc), Paragraph(f"<b>Adendas</b><br/>{n_a}", celc),
                  Paragraph(f"<b>Emitidos</b><br/>{ce['EMITIDO']}", celc), Paragraph(f"<b>Borradores</b><br/>{ce['BORRADOR']}", celc), Paragraph(f"<b>Anulados</b><br/>{ce['ANULADO']}", celc),
                  Paragraph(f"<b>Suma de haberes/honorarios mensuales (principales emitidos)</b><br/>Bs {bs(mens)}", celc)]], colWidths=[2.4 * cm, 3.4 * cm, 2.4 * cm, 2.4 * cm, 2.4 * cm, 2.4 * cm, 8.2 * cm])
    res.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, TINTA), ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#E3D3BF")), ("BACKGROUND", (0, 0), (-1, -1), CREMA),
                             ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    el += [res, Spacer(1, 10)]

    # ---- detalle
    cab = ["N°", "Código", "Documento", "Servidor / C.I.", "Modalidad", "Cargo / servicio", "Part.", "Monto mensual Bs", "Inicio", "Plazo", "Fin", "Suscrip.", "Estado", "Modelo (v.)"]
    filas = [[Paragraph(f"<b>{h}</b>", st("h", fontSize=7.3, leading=9, textColor=colors.white, alignment=TA_CENTER)) for h in cab]]
    estilos = []
    for i, c in enumerate(docs, 1):
        es_ad = c.tipo == "ADENDA"
        filas.append([Paragraph(str(i), celc), Paragraph(escape(c.codigo or "(sin código: borrador)"), cel),
                      Paragraph(("&nbsp;&nbsp;– " if es_ad else "") + (f"Adenda N° {c.nro_adenda or '—'}" if es_ad else "Contrato principal"), cel),
                      Paragraph(f"{escape(c.empleado.nombre_completo)}<br/>{escape(c.empleado.ci_completo)}", cel), Paragraph(MOD[c.modalidad], cel),
                      Paragraph(escape(c.cargo), cel), Paragraph(c.partida, celc), Paragraph(bs(c.monto), st("m", fontSize=7.3, leading=9, alignment=2)),
                      Paragraph(f"{c.fecha_inicio:%d/%m/%Y}", celc), Paragraph(_plazo(c), celc), Paragraph(f"{c.fecha_fin:%d/%m/%Y}", celc),
                      Paragraph(f"{c.fecha_suscripcion:%d/%m/%Y}", celc), Paragraph(EST[c.estado], celc), Paragraph(escape(f"{c.modelo_nombre} (v{c.modelo_version})"), cel)])
        if es_ad:
            estilos.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#FFF9F1")))
        if c.estado == "ANULADO":
            estilos.append(("TEXTCOLOR", (0, i), (-1, i), colors.HexColor("#9A9A9A")))
    anchos = [0.8, 3.7, 2.2, 3.6, 1.8, 3.0, 1.3, 1.9, 1.9, 1.5, 1.9, 1.9, 1.7, 3.6]
    t = Table(filas, colWidths=[a * cm for a in anchos], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), TINTA), ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#CDB8A0")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                           ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5), ("LEFTPADDING", (0, 0), (-1, -1), 2.5), ("RIGHTPADDING", (0, 0), (-1, -1), 2.5)] + estilos))
    if len(filas) == 1:
        filas.append([Paragraph("Sin contratos ni adendas con los filtros indicados", cel)] + [""] * 13)
    el += [Paragraph("<b>1. Contratos y adendas</b>", st("s", fontSize=10, leading=13, textColor=TINTA)), Spacer(1, 3), t, Spacer(1, 10)]

    # ---- modelos utilizados
    el.append(Paragraph("<b>2. Modelos utilizados</b> (texto base para la revisión jurídica)", st("s2", fontSize=10, leading=13, textColor=TINTA)))
    usos = Counter()
    for c in docs:
        usos[(c.modelo_nombre, c.modelo_version)] += 1
    mods = db.execute(select(ContratoModelo).order_by(ContratoModelo.tipo.desc(), ContratoModelo.id)).scalars().all()
    fm = [[Paragraph(f"<b>{h}</b>", st("h2", fontSize=7.5, leading=9, textColor=colors.white, alignment=TA_CENTER)) for h in ("Modelo", "Tipo", "Modalidad", "Versión", "Origen", "Activo", "Documentos elaborados", "Huella SHA-256 (12)")]]
    for m in mods:
        fm.append([Paragraph(escape(m.nombre), cel), Paragraph("Contrato" if m.tipo == "PRINCIPAL" else f"Adenda {'N° 1' if m.adenda_nro == 1 else 'N° 2+' if m.adenda_nro == 2 else ''}", cel),
                   Paragraph({"TODAS": "Todas", **MOD}[m.modalidad], cel), Paragraph(str(m.version), celc), Paragraph("Modelo base del sistema" if m.es_base else "Cargado por la institución", cel),
                   Paragraph("Sí" if m.activo else "No", celc), Paragraph(str(usos.get((m.nombre, m.version), 0)), celc), Paragraph(m.sha256[:12], celc)])
    tm = Table(fm, colWidths=[8 * cm, 2.4 * cm, 2.6 * cm, 1.5 * cm, 4.4 * cm, 1.3 * cm, 3 * cm, 3.2 * cm], repeatRows=1)
    tm.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), TINTA), ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#CDB8A0")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    el += [Spacer(1, 3), tm, Spacer(1, 10)]

    # ---- observaciones para la revisión
    obs = []
    for c in docs:
        if c.estado == "ANULADO":
            continue
        for a in json.loads(c.advertencias or "[]"):
            obs.append(f"<b>{escape(c.codigo or 'Borrador #' + str(c.id))}</b> — {escape(c.empleado.nombre_completo)}: {escape(a)}")
    por_venc = []
    for c in docs:
        if c.tipo == "PRINCIPAL" and c.estado == "EMITIDO":
            fin = fin_vigente(db, c)
            e = estado_vigencia(fin, hoy, cfg.dias_alerta)
            if e != "VIGENTE":
                por_venc.append(f"<b>{escape(c.codigo)}</b> — {escape(c.empleado.nombre_completo)}: {'venció' if e == 'VENCIDO' else 'vence'} el {fin:%d/%m/%Y}"
                                f" ({'hace ' + str((hoy - fin).days) if e == 'VENCIDO' else 'en ' + str((fin - hoy).days)} días)")
    el.append(Paragraph("<b>3. Observaciones para la revisión</b>", st("s3", fontSize=10, leading=13, textColor=TINTA)))
    items = obs + por_venc or ["Sin observaciones automáticas."]
    for it in items[:60]:
        el.append(Paragraph("• " + it, st("o", fontSize=8, leading=10.5, leftIndent=10, firstLineIndent=-8)))
    el += [Spacer(1, 26), Table([[Paragraph("_______________________________<br/><b>Elaborado por</b><br/>Recursos Humanos", celc), Paragraph("_______________________________<br/><b>Revisado por</b><br/>Unidad Jurídica", celc),
                                   Paragraph("_______________________________<br/><b>Aprobado por</b><br/>" + escape(ent.aprobador_cargo), celc)]], colWidths=[8 * cm] * 3)]
    doc.build(el, onFirstPage=pie, onLaterPages=pie)
    return buf.getvalue()
