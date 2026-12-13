"""Informe de Evaluación y Recomendación (.docx) con la estructura formal del sector público boliviano."""
from __future__ import annotations

from datetime import date

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from ..rules import catalogo as C
from ..rules import engine as E
from ..util.numeros import fmt, numero_a_literal

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def _asegurar_plantillas():
    """PyInstaller: python-docx abre «docx/parts/../templates/*.xml»; en el paquete `docx/parts` no existe como
    carpeta real y el sistema no puede resolver el «..». Se crea para que la ruta sea válida."""
    import os
    import sys
    base = getattr(sys, "_MEIPASS", None)
    if base:
        os.makedirs(os.path.join(base, "docx", "parts"), exist_ok=True)


def fecha_larga(d: date) -> str:
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def _sombrear(celda, color="D9E2F3"):
    tcPr = celda._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tcPr.append(shd)


def _anchos(t, anchos):
    """Fija anchos (cm) de forma que Word y LibreOffice los respeten."""
    t.autofit = False
    for i, w in enumerate(anchos):
        t.columns[i].width = Cm(w)
        for row in t.rows:
            row.cells[i].width = Cm(w)


def _tabla(doc, encabezados, filas, anchos=None, tam=8, color_estado=None):
    t = doc.add_table(rows=1, cols=len(encabezados))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(encabezados):
        c = t.rows[0].cells[i]
        c.text = ""
        r = c.paragraphs[0].add_run(h)
        r.bold, r.font.size = True, Pt(tam)
        _sombrear(c)
    for fila in filas:
        cs = t.add_row().cells
        for i, v in enumerate(fila):
            cs[i].text = ""
            p = cs[i].paragraphs[0]
            r = p.add_run("" if v is None else str(v))
            r.font.size = Pt(tam)
            if color_estado is not None and i == color_estado:
                r.bold = True
                r.font.color.rgb = RGBColor(0xC0, 0, 0) if "DESCALIFICA" in str(v) else RGBColor(0, 0x70, 0x30)
    _anchos(t, anchos or [16.9 / len(encabezados)] * len(encabezados))
    # repetir encabezado en cada página
    trPr = t.rows[0]._tr.get_or_add_trPr()
    h = OxmlElement("w:tblHeader")
    h.set(qn("w:val"), "true")
    trPr.append(h)
    doc.add_paragraph()
    return t


def _p(doc, texto="", negrita=False, tam=10.5, alinear=None, cursiva=False, sangria=None):
    p = doc.add_paragraph()
    r = p.add_run(texto)
    r.bold, r.italic, r.font.size = negrita, cursiva, Pt(tam)
    if alinear == "c":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif alinear == "j":
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if sangria:
        p.paragraph_format.left_indent = Cm(sangria)
    p.paragraph_format.space_after = Pt(4)
    return p


def _h(doc, texto):
    p = _p(doc, texto, True, 11.5)
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.keep_with_next = True
    return p


def _estado_actividad(a):
    return {"REALIZADA": "Realizada", "NO_CORRESPONDE": "No corresponde"}.get(a["estado"], "—")


def generar_docx(ctx, ruta) -> None:
    _asegurar_plantillas()
    pr, cfg, res = ctx.proceso, ctx.cfg, ctx.res
    modelo = cfg.modelo
    nom = {p.id: p.nombre for p in ctx.proponentes}
    multi = cfg.multi
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.59), Cm(27.94)
    sec.left_margin = sec.right_margin = Cm(2.2)
    sec.top_margin = sec.bottom_margin = Cm(2.0)
    st = doc.styles["Normal"]
    st.font.name, st.font.size = "Arial", Pt(10.5)

    if ctx.borrador:
        hp = sec.header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = hp.add_run("BORRADOR – SIN VALIDEZ LEGAL (pendiente de revisión y firma del Responsable de Evaluación)")
        r.bold, r.font.color.rgb, r.font.size = True, RGBColor(0xC0, 0, 0), Pt(9)
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run(f"CUCE {pr['cuce']} · Informe de Evaluación y Recomendación · v{ctx.version}")
    r.font.size = Pt(8)

    # ------------------------------------------------ Encabezado institucional
    _p(doc, "ESTADO PLURINACIONAL DE BOLIVIA", True, 11, "c")
    _p(doc, pr["entidad"].upper(), True, 11, "c")
    _p(doc, "INFORME DE EVALUACIÓN Y RECOMENDACIÓN", True, 14, "c")
    _p(doc, f"CITE: {pr['cite'] or '…………………………………'}", True, 10.5, "c")
    _p(doc, f"Fecha: {fecha_larga(ctx.fecha)}", False, 10.5, "c")

    cab = doc.add_table(rows=0, cols=2)
    for k, v in [("A:", f"{pr['rpa'] or '[Nombre del RPA]'}\n{pr['rpa_cargo'] or 'RESPONSABLE DEL PROCESO DE CONTRATACIÓN DE APOYO NACIONAL A LA PRODUCCIÓN Y EMPLEO (RPA)'}"),
                 ("DE:", "\n".join(f"{n} – {c}" for n, c in ctx.firmantes)),
                 ("REF.:", f"EVALUACIÓN Y RECOMENDACIÓN – CUCE {pr['cuce']}\n{pr['objeto'].upper()}")]:
        c = cab.add_row().cells
        c[0].text, c[1].text = "", ""
        c[0].paragraphs[0].add_run(k).bold = True
        c[1].paragraphs[0].add_run(v)
    _anchos(cab, [2.2, 14.7])
    _p(doc, "_" * 90, False, 8)

    # ------------------------------------------------ 1. Antecedentes
    _h(doc, "1. ANTECEDENTES")
    _p(doc, (f"La entidad {pr['entidad']} convocó, bajo la modalidad de Apoyo Nacional a la Producción y Empleo (ANPE) del D.S. N° 0181 "
             f"(NB-SABS), al proceso identificado con CUCE {pr['cuce']}, cuyo objeto es: «{pr['objeto']}». Se aplicó el Documento Base de "
             f"Contratación (DBC) modelo «{modelo.nombre}»"
             f"{' – ' + dict(modelo.variantes).get(pr['variante'], '') if pr['variante'] else ''}, con Precio Referencial de Bs {fmt(pr['precio_referencial'])} "
             f"({numero_a_literal(pr['precio_referencial'])}), método de selección y adjudicación «{C.METODOS[cfg.metodo]}» y forma de adjudicación "
             f"«{C.FORMAS_ADJ[cfg.forma_adjudicacion]}»."
             f"{' Plazo referencial: ' + pr['plazo_referencial'] + '.' if pr['plazo_referencial'] else ''}"), alinear="j")
    if pr.get("unidad_solicitante"):
        _p(doc, f"Las Especificaciones Técnicas / Términos de Referencia fueron elaborados por la Unidad Solicitante: {pr['unidad_solicitante']}.", alinear="j")
    _p(doc, "Actividades administrativas previas a la presentación de propuestas:", True)
    _tabla(doc, ["Actividad", "Fecha", "Hora", "Estado", "Observaciones / resumen de aclaraciones"],
           [[C.ACTIVIDADES_LABEL[a["tipo"]], a["fecha"] or "—", a["hora"] or "—", _estado_actividad(a), a["observaciones"] or "—"] for a in ctx.actividades],
           [3.6, 1.9, 1.3, 2.1, 8.4])
    if ctx.cronograma:
        _p(doc, "Cronograma del proceso:", True)
        _tabla(doc, ["Actividad", "Fecha", "Hora"], [[c["actividad"], c["fecha"], c["hora"]] for c in ctx.cronograma], [10, 3, 3])

    # ------------------------------------------------ 2. Recepción y apertura
    _h(doc, "2. RECEPCIÓN Y APERTURA DE PROPUESTAS")
    n = len(ctx.proponentes)
    if n == 0:
        _p(doc, "No se recibieron propuestas dentro del plazo establecido en el DBC.", alinear="j")
    else:
        _p(doc, (f"Dentro del plazo se recibieron {n} propuesta{'s' if n != 1 else ''} electrónica{'s' if n != 1 else ''} (RUPE/SICOES). "
                 f"En el acto de apertura se verificó la presentación de los documentos exigidos mediante el {modelo.form_v1} "
                 f"(metodología PRESENTÓ / NO PRESENTÓ), con el siguiente resultado:"), alinear="j")
        codigos = []
        for p in ctx.proponentes:
            for f in res.preliminar[p.id].v1:
                if f.codigo not in codigos:
                    codigos.append(f.codigo)
        filas = []
        for p in ctx.proponentes:
            v = {f.codigo: f for f in res.preliminar[p.id].v1}
            filas.append([p.orden, p.nombre] + [("P" if v[c].estado == E.SI else "NP") if c in v else "—" for c in codigos] +
                         [("Sí" if res.preliminar[p.id].garantia_requerida else "No exigible")])
        resto = 16.9 - 0.8 - 4.2 - 2.0
        _tabla(doc, ["N°", "Proponente"] + codigos + ["Garantía"], filas, [0.8, 4.2] + [resto / max(len(codigos), 1)] * len(codigos) + [2.0], tam=7)
        _p(doc, "P = PRESENTÓ · NP = NO PRESENTÓ · — = no aplica al tipo de proponente.", cursiva=True, tam=8)
        filas = []
        for p in ctx.proponentes:
            req = res.preliminar[p.id].garantia_requerida
            filas.append([p.nombre, ctx.extra_prop[p.id]["nit"] or "—", f"{ctx.extra_prop[p.id]['fecha']} {ctx.extra_prop[p.id]['hora']}",
                          (f"Bs {fmt(p.garantia.monto)} (exigido Bs {fmt(res.preliminar[p.id].garantia_monto_exigido)})" if req and p.garantia.presentada
                           else ("NO PRESENTÓ" if req else "No exigible (Precio Referencial ≤ Bs 200.000)"))])
        _tabla(doc, ["Proponente", "NIT", "Recepción", "Garantía de Seriedad de Propuesta"], filas, [5, 2.5, 3, 6.5])

    # ------------------------------------------------ 3. Evaluación preliminar
    _h(doc, "3. EVALUACIÓN PRELIMINAR")
    if n:
        _p(doc, ("Se aplicaron los criterios de subsanabilidad y las causales de descalificación del DBC: cumplimiento de la Declaración Jurada (A-1), "
                 "firma de los formularios, garantía de seriedad, propuesta económica no mayor al Precio Referencial, error aritmético no mayor al 2 %, "
                 "ausencia de borrones/tachaduras y de alternativas. Resultado por proponente:"), alinear="j")
        filas = []
        for p in ctx.proponentes:
            rp = res.preliminar[p.id]
            just = "; ".join(c.completo() for c in rp.causales) or "Cumple los requisitos de la evaluación preliminar."
            filas.append([p.nombre, rp.estado, just, "; ".join(rp.subsanables) or "—"])
        _tabla(doc, ["Proponente", "Estado", "Justificación normativa", "Observaciones subsanables"], filas, [4, 2.2, 7, 3.8], color_estado=1)
    else:
        _p(doc, "No corresponde por no haberse presentado propuestas.")

    # ------------------------------------------------ 4. Evaluación económica y técnica
    _h(doc, "4. EVALUACIÓN ECONÓMICA Y TÉCNICA")
    _p(doc, f"Método aplicado: {C.METODOS[cfg.metodo]}. {modelo.form_v2}. {modelo.form_v3}.", alinear="j")
    for u in ctx.unidades:
        titulo = f"{C.FORMAS_ADJ[cfg.forma_adjudicacion].replace('Por ', '')[:-1] if multi else 'Total'}: {u.descripcion}" if multi else "Total del proceso"
        _p(doc, f"4.{ctx.unidades.index(u) + 1} {titulo} (Precio Referencial Bs {fmt(u.precio_referencial)})", True)
        econ = [res.economica[(p.id, u.id)] for p in ctx.proponentes if (p.id, u.id) in res.economica]
        if econ:
            filas = []
            for e in econ:
                filas.append([nom[e.proponente_id], fmt(e.total_numeral), fmt(e.total_corregido), (f"{e.factor} ({C.MARGENES[e.margen].nombre})" if e.margen else "—"),
                              fmt(e.precio_ajustado), fmt(e.puntaje_econ) if cfg.metodo == C.CPTC else "—", e.estado])
            _tabla(doc, ["Proponente", "Monto ofertado", "Monto corregido", "Margen de preferencia", "Precio ajustado", "Puntaje económico", "Estado"], filas,
                   [4.2, 2.2, 2.2, 3, 2.2, 1.8, 1.8], 7.5, color_estado=6)
            for e in econ:
                for c in e.correcciones:
                    _p(doc, f"• {nom[e.proponente_id]}: {c}.", tam=9, sangria=0.5)
                for c in e.causales:
                    _p(doc, f"• {nom[e.proponente_id]} – DESCALIFICA: {c.completo()}", tam=9, sangria=0.5)
        tecs = [res.tecnica[(p.id, u.id)] for p in ctx.proponentes if (p.id, u.id) in res.tecnica]
        if tecs:
            _p(doc, "Evaluación de Especificaciones Técnicas / TDR (CUMPLE / NO CUMPLE) y condiciones adicionales:", True, 10)
            filas = []
            for t in tecs:
                rels = [q for q in ctx.requisitos if q.unidad_id in (None, u.id)]
                cum = sum(1 for q in rels if q.tipo == "CUMPLE" and ctx.tec.get((t.proponente_id, q.id), E.TecInput()).resultado == E.CUMPLE)
                tot = sum(1 for q in rels if q.tipo == "CUMPLE")
                filas.append([nom[t.proponente_id], f"{cum} de {tot}", fmt(t.pts_adicionales) if cfg.ponderacion().estructura == C.EST_CUMPLE_ADIC else fmt(t.pts_criterios),
                              fmt(t.puntaje_tec) if cfg.metodo != C.PEMB else "—", t.estado])
            _tabla(doc, ["Proponente", "Requisitos que CUMPLE", "Puntaje condiciones adicionales / criterios", "Puntaje técnico", "Estado"], filas, [5, 3, 4, 2.5, 2.5], 8, color_estado=4)
            mej = [(nom[pid], f"{q.codigo} («{q.descripcion[:70]}»)", d["observacion"]) for (pid, rid), d in ctx.tec_detalle.items()
                   for q in ctx.requisitos if q.id == rid and d["mejora"] and q.tipo == "CUMPLE" and q.unidad_id in (None, u.id)
                   and ctx.tec.get((pid, rid), E.TecInput()).resultado == E.CUMPLE]
            if mej:
                _p(doc, "Mejoras técnicas beneficiosas para la entidad (se consideran CUMPLE):", True, 9.5)
                for a, b, c in mej:
                    _p(doc, f"• {a} – requisito {b}{': ' + c if c else ''}.", tam=9, sangria=0.5)
            for t in tecs:
                for c in t.causales:
                    _p(doc, f"• {nom[t.proponente_id]} – DESCALIFICA: {c.completo()}", tam=9, sangria=0.5)
        filas = [f for f in res.resumen if f.unidad_id == u.id]
        if filas:
            _p(doc, "Cuadro comparativo y orden de prelación:", True, 10)
            ordenadas = sorted(filas, key=lambda f: (f.orden is None, f.orden or 0))
            _tabla(doc, ["Orden", "Proponente", "Precio ajustado (Bs)", "P. económico", "P. técnico", "Total", "Estado"],
                   [[f.orden or "—", f.nombre, fmt(f.precio_ajustado) if f.precio_ajustado else "—", fmt(f.puntaje_econ) if cfg.metodo == C.CPTC else "—",
                     fmt(f.puntaje_tec) if cfg.metodo != C.PEMB else "—", fmt(f.puntaje_total) if f.puntaje_total is not None else "—", f.estado] for f in ordenadas],
                   [1.4, 5, 2.8, 2, 2, 1.8, 2.4], 8, color_estado=6)
    descal = [f for f in res.resumen if f.estado == E.DESCALIFICA]
    if descal:
        _p(doc, "Motivación de las descalificaciones:", True)
        for f in descal:
            _p(doc, f"• {f.nombre}{' (' + next((u.descripcion for u in ctx.unidades if u.id == f.unidad_id), '') + ')' if multi else ''}: {f.motivo}", tam=9.5, sangria=0.5, alinear="j")
    if res.advertencias:
        _p(doc, "Observaciones de consistencia:", True)
        for a in res.advertencias:
            _p(doc, f"• {a}", tam=9, sangria=0.5)

    # ------------------------------------------------ 5. Conclusiones
    _h(doc, "5. CONCLUSIONES")
    habil = [f for f in res.resumen if f.estado == E.CONTINUA]
    concl = [f"Se recibieron {n} propuesta(s); {sum(1 for p in ctx.proponentes if res.estado_global[p.id] == E.DESCALIFICA)} fueron descalificadas en alguna etapa de la evaluación."]
    if habil:
        concl.append(f"{len(habil)} propuesta(s) habilitada(s) cumplen con los requisitos legales, administrativos, económicos y técnicos del DBC.")
    for d in res.decisiones:
        etq = f"«{d.unidad}»: " if multi else ""
        concl.append(etq + (f"la propuesta de {d.proponente} es la mejor evaluada." if d.tipo == E.ADJUDICAR else
                            "ninguna propuesta resultó habilitada." if d.tipo == E.DESIERTA else "evaluación técnica incompleta."))
    for i, c in enumerate(concl, 1):
        _p(doc, f"{i}. {c[0].upper() + c[1:]}", alinear="j", sangria=0.4)

    # ------------------------------------------------ 6. Recomendación
    _h(doc, "6. RECOMENDACIÓN")
    _p(doc, "En mérito a lo expuesto, y de conformidad con el D.S. N° 0181 (NB-SABS) y el DBC, se recomienda al RPA:", alinear="j")
    for d in res.decisiones:
        etq = f"{C.FORMAS_ADJ[cfg.forma_adjudicacion].replace('Por ', '').rstrip('s')} «{d.unidad}»: " if multi else ""
        if d.tipo == E.ADJUDICAR:
            _p(doc, (f"{etq}ADJUDICAR el proceso a la empresa/proponente {d.proponente}, por el monto de Bs {fmt(d.monto)} ({numero_a_literal(d.monto)})"
                     f"{', con un plazo de ' + d.plazo if d.plazo else ''}. {d.fundamento}"), True, alinear="j", sangria=0.4)
        elif d.tipo == E.DESIERTA:
            _p(doc, f"{etq}DECLARAR DESIERTA la contratación. Causal: {d.fundamento}", True, alinear="j", sangria=0.4)
        else:
            _p(doc, f"{etq}EVALUACIÓN PENDIENTE: {d.fundamento}", True, alinear="j", sangria=0.4)
    _p(doc, "Es cuanto se informa para los fines consiguientes.", alinear="j")

    # ------------------------------------------------ Firmas
    doc.add_paragraph()
    t = doc.add_table(rows=1, cols=len(ctx.firmantes))
    for i, (nombre, cargo) in enumerate(ctx.firmantes):
        c = t.rows[0].cells[i]
        c.text = ""
        c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        c.paragraphs[0].add_run("\n\n\n______________________________\n").font.size = Pt(9)
        r = c.paragraphs[0].add_run(f"{nombre}\n{cargo}")
        r.bold, r.font.size = True, Pt(9)
    doc.save(str(ruta))
