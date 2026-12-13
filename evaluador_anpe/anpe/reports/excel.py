"""Libro de Tablas de Evaluación (.xlsx) con fórmulas dinámicas que reproducen los Formularios V-1, V-2/V-3 y el
resumen del Anexo 2 del DBC. Los precios corregidos, factores, puntajes y órdenes se CALCULAN en Excel:
si el evaluador modifica un dato (precio, CUMPLE/NO CUMPLE, puntaje) el libro se recalcula."""
from __future__ import annotations

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.formula import ArrayFormula

from ..rules import catalogo as C
from ..rules import engine as E

AZUL = PatternFill("solid", fgColor="1F3864")
GRIS = PatternFill("solid", fgColor="D9E2F3")
VERDE = PatternFill("solid", fgColor="C6EFCE")
ROJO = PatternFill("solid", fgColor="FFC7CE")
AMAR = PatternFill("solid", fgColor="FFEB9C")
FINO = Side(style="thin", color="808080")
BORDE = Border(left=FINO, right=FINO, top=FINO, bottom=FINO)
WRAP = Alignment(wrap_text=True, vertical="center", horizontal="center")
WRAPL = Alignment(wrap_text=True, vertical="center")
TOL = 0.02

S_V1, S_ECO, S_TEC, S_RES = "Formulario V-1", "Evaluación Económica", "Formulario V-2 y V-3", "Resumen de Evaluación"


def q(hoja: str) -> str:
    return "'" + hoja + "'"


def _cab(ws, fila, textos, ancho=None):
    for i, t in enumerate(textos, 1):
        c = ws.cell(fila, i, t)
        c.font, c.fill, c.alignment, c.border = Font(bold=True, color="FFFFFF", size=9), AZUL, WRAP, BORDE
    ws.row_dimensions[fila].height = 42
    for i, w in enumerate(ancho or [], 1):
        ws.column_dimensions[L(i)].width = w


def _titulo(ws, ctx, texto, ncols):
    ws["A1"] = texto
    ws["A1"].font = Font(bold=True, size=13, color="1F3864")
    ws["A2"] = f"CUCE {ctx.proceso['cuce']} · {ctx.proceso['objeto']}"
    ws["A3"] = (f"{ctx.cfg.modelo.nombre} · Método: {C.METODOS[ctx.cfg.metodo]} · Adjudicación: {C.FORMAS_ADJ[ctx.cfg.forma_adjudicacion]} · "
                f"Precio Referencial Bs {ctx.cfg.precio_referencial:,.2f}")
    if ctx.borrador:
        ws["A4"] = "BORRADOR – SIN VALIDEZ LEGAL"
        ws["A4"].font = Font(bold=True, color="C00000")
    for r in (2, 3):
        ws.cell(r, 1).font = Font(size=9, italic=True)


def _celda(ws, f, c, v, fmt=None, fill=None, bold=False, al=WRAPL):
    x = ws.cell(f, c, v)
    x.border, x.alignment = BORDE, al
    x.font = Font(size=9, bold=bold)
    if fmt:
        x.number_format = fmt
    if fill:
        x.fill = fill
    return x


def _semaforo(ws, rango):
    ws.conditional_formatting.add(rango, FormulaRule(formula=[f'ISNUMBER(SEARCH("DESCALIFICA",{rango.split(":")[0]}))'], fill=ROJO))
    a = rango.split(":")[0]
    ws.conditional_formatting.add(rango, FormulaRule(formula=[f'OR(ISNUMBER(SEARCH("NO ",{a})),{a}="NO")'], fill=ROJO))
    ws.conditional_formatting.add(rango, FormulaRule(formula=[f'ISNUMBER(SEARCH("PENDIENTE",{rango.split(":")[0]}))'], fill=AMAR))
    ws.conditional_formatting.add(rango, FormulaRule(formula=[f'OR({a}="CUMPLE",{a}="PRESENTÓ",{a}="CONTINÚA",{a}="SÍ",{a}="HABILITADA")'], fill=VERDE))


def generar_xlsx(ctx, ruta) -> None:
    wb = Workbook()
    reg: dict = {}  # direcciones entre hojas
    _hoja_v1(wb, ctx, reg)
    _hoja_tec(wb, ctx, reg)  # antes que económica: la económica referencia el estado técnico
    _hoja_eco(wb, ctx, reg)
    _hoja_resumen(wb, ctx, reg)
    wb.move_sheet(S_ECO, offset=-1)  # orden final: V-1, Económica, V-2/V-3, Resumen
    for ws in wb.worksheets:  # listos para imprimir y firmar: horizontal, ajustado al ancho de la hoja
        ws.page_setup.orientation = "landscape"
        ws.page_setup.paperSize = ws.PAPERSIZE_LEGAL
        ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.print_options.horizontalCentered = True
        ws.page_margins.left = ws.page_margins.right = 0.4
        ws.oddFooter.center.text = "CUCE " + ctx.proceso["cuce"] + " – Página &P de &N"
    wb.save(str(ruta))


# ===================================================================== V-1
def _hoja_v1(wb, ctx, reg):
    ws = wb.active
    ws.title = S_V1
    res, cfg = ctx.res, ctx.cfg
    _titulo(ws, ctx, ctx.cfg.modelo.form_v1, 10)
    codigos, nombres = [], {}
    for p in ctx.proponentes:
        for f in res.preliminar[p.id].v1:
            if f.codigo not in codigos:
                codigos.append(f.codigo)
                nombres[f.codigo] = f.nombre
    enc = ["N°", "Proponente", "NIT"] + [f"{c}\n{nombres[c][:34]}" for c in codigos] + [
        "Garantía exigida (Bs)", "Garantía presentada (Bs)", "Garantía", "Firmas (A-1 y otros)", "DJ A-1 cumple", "Borrones / alternativas / errores no subsanables",
        "N° NO PRESENTÓ", "ESTADO (CONTINÚA / DESCALIFICA)", "Justificación normativa"]
    fila_h = 6
    _cab(ws, fila_h, enc, [5, 30, 12] + [13] * len(codigos) + [13, 13, 14, 14, 10, 18, 10, 18, 70])
    dv = DataValidation(type="list", formula1='"PRESENTÓ,NO PRESENTÓ,N/A"', allow_blank=True)
    ws.add_data_validation(dv)
    c0, c1 = 4, 3 + len(codigos)
    for i, p in enumerate(ctx.proponentes):
        f = fila_h + 1 + i
        rp = res.preliminar[p.id]
        v = {x.codigo: x for x in rp.v1}
        _celda(ws, f, 1, p.orden, al=WRAP)
        _celda(ws, f, 2, p.nombre, bold=True)
        _celda(ws, f, 3, ctx.extra_prop[p.id]["nit"])
        for j, cod in enumerate(codigos):
            x = _celda(ws, f, c0 + j, (v[cod].estado if cod in v else "N/A"), al=WRAP)
            dv.add(x)
        col = c1 + 1
        _celda(ws, f, col, float(rp.garantia_monto_exigido), "#,##0.00")
        _celda(ws, f, col + 1, float(p.garantia.monto) if p.garantia.presentada else 0, "#,##0.00")
        ge, gp = f"{L(col)}{f}", f"{L(col + 1)}{f}"
        _celda(ws, f, col + 2, f'=IF({ge}=0,"NO EXIGIBLE",IF({gp}>={ge},"CUMPLE","NO CUMPLE"))', al=WRAP)
        firmas = [x for x in rp.v1 if x.firma != "N/A"]
        _celda(ws, f, col + 3, "OK" if all(x.firma == "OK" for x in firmas) else "FALTA: " + ", ".join(x.codigo for x in firmas if x.firma == "FALTA"), al=WRAP)
        _celda(ws, f, col + 4, "SÍ" if p.dj_cumple else "NO", al=WRAP)
        extra = [x for x, b in (("borrones", p.borrones), ("alternativas", p.alternativas)) if b] + list(p.errores_no_subsanables)
        _celda(ws, f, col + 5, ", ".join(extra) or "—")
        _celda(ws, f, col + 6, f'=COUNTIF({L(c0)}{f}:{L(c1)}{f},"NO PRESENTÓ")', al=WRAP)
        est = _celda(ws, f, col + 7, rp.estado, bold=True, al=WRAP)
        est.fill = ROJO if rp.estado == E.DESCALIFICA else VERDE
        _celda(ws, f, col + 8, "; ".join(c.completo() for c in rp.causales) or ("; ".join(rp.subsanables) or "Cumple."))
        ws.row_dimensions[f].height = 48
        reg[("prelim", p.id)] = f"{q(S_V1)}!${L(col + 7)}${f}"
    ult = fila_h + len(ctx.proponentes)
    if ctx.proponentes:
        _semaforo(ws, f"{L(c0)}{fila_h + 1}:{L(c1)}{ult}")
        ws.conditional_formatting.add(f"{L(c1 + 3)}{fila_h + 1}:{L(c1 + 3)}{ult}", CellIsRule(operator="equal", formula=['"NO CUMPLE"'], fill=ROJO))
    ws.cell(ult + 2, 1, "El estado fue determinado por el motor D.S. N° 0181 con los datos de la verificación; la Comisión puede modificar los PRESENTÓ/NO PRESENTÓ (lista desplegable) pero debe registrar la decisión en la aplicación.").font = Font(size=8, italic=True)
    ws.freeze_panes = ws.cell(fila_h + 1, 3)


# ===================================================================== V-2 / V-3 (técnica)
def _hoja_tec(wb, ctx, reg):
    ws = wb.create_sheet(S_TEC)
    cfg, res = ctx.cfg, ctx.res
    pond = cfg.ponderacion()
    _titulo(ws, ctx, f"{cfg.modelo.form_v2}  /  {cfg.modelo.form_v3}", 8)
    props = ctx.proponentes
    fila = 6
    for u in ctx.unidades:
        ws.cell(fila, 1, f"{u.descripcion} · Precio referencial Bs {float(u.precio_referencial):,.2f}").font = Font(bold=True, size=11)
        fila += 1
        _cab(ws, fila, ["Código", "Especificación técnica / TDR / criterio", "Tipo", "Oblig.", "Máx. pts"] + [p.nombre for p in props],
             [8, 70, 10, 8, 9] + [18] * len(props))
        fila += 1
        rels = [r for r in ctx.requisitos if r.unidad_id in (None, u.id)]
        ini = fila
        dv = DataValidation(type="list", formula1='"CUMPLE,NO CUMPLE,PENDIENTE"', allow_blank=True)
        ws.add_data_validation(dv)
        for r in rels:
            _celda(ws, fila, 1, r.codigo, al=WRAP)
            _celda(ws, fila, 2, r.descripcion)
            _celda(ws, fila, 3, r.tipo, al=WRAP)
            _celda(ws, fila, 4, "SÍ" if r.obligatorio else "NO", al=WRAP)
            _celda(ws, fila, 5, float(r.puntaje_max) if r.tipo == "PUNTAJE" else None, "0.00", al=WRAP)
            for j, p in enumerate(props):
                evaluable = (p.id, u.id) in res.tecnica
                t = ctx.tec.get((p.id, r.id))
                if not evaluable:
                    v = "N/E"
                elif r.tipo == "CUMPLE":
                    v = (t.resultado if t else "PENDIENTE")
                else:
                    v = float(t.puntaje) if t and t.resultado != "PENDIENTE" else "PENDIENTE"
                x = _celda(ws, fila, 6 + j, v, "0.00" if isinstance(v, float) else None, al=WRAP)
                if evaluable and r.tipo == "CUMPLE":
                    dv.add(x)
            fila += 1
        fin = fila - 1
        if rels:
            _semaforo(ws, f"{L(6)}{ini}:{L(5 + len(props))}{fin}")
        # filas resumen por proponente
        etiquetas = ["N° NO CUMPLE obligatorios", "N° PENDIENTES", "Σ puntaje criterios (bruto)", "Puntaje CUMPLE (EE.TT.)", "Puntaje condiciones adicionales (C-2)",
                     "PUNTAJE TÉCNICO", "ESTADO TÉCNICO"]
        base = fila + 1
        for k, et in enumerate(etiquetas):
            c = ws.cell(base + k, 2, et)
            c.font, c.fill, c.border = Font(bold=True, size=9), GRIS, BORDE
        tipo_r, obl_r, max_r = f"$C${ini}:$C${fin}", f"$D${ini}:$D${fin}", f"$E${ini}:$E${fin}"
        for j, p in enumerate(props):
            col = L(6 + j)
            rng = f"{col}{ini}:{col}{fin}"
            r_nc, r_pe, r_sum, r_cum, r_adic, r_pt, r_est = (base + k for k in range(7))
            if (p.id, u.id) not in res.tecnica:
                for k in range(7):
                    _celda(ws, base + k, 6 + j, "N/E", al=WRAP)
                reg[("tec_estado", p.id, u.id)] = None
                continue
            if rels:
                _celda(ws, r_nc, 6 + j, f'=COUNTIFS({tipo_r},"CUMPLE",{obl_r},"SÍ",{rng},"NO CUMPLE")', al=WRAP)
                _celda(ws, r_pe, 6 + j, f'=COUNTIF({rng},"PENDIENTE")', al=WRAP)
                _celda(ws, r_sum, 6 + j, f'=SUMIFS({rng},{tipo_r},"PUNTAJE")', "0.00", al=WRAP)
            else:
                for rr in (r_nc, r_pe, r_sum):
                    _celda(ws, rr, 6 + j, 0, al=WRAP)
            nc, pe, sm = f"{col}{r_nc}", f"{col}{r_pe}", f"{col}{r_sum}"
            if cfg.metodo in (C.PEMB, C.MC):
                _celda(ws, r_cum, 6 + j, 0, "0.00", al=WRAP)
                _celda(ws, r_adic, 6 + j, 0, "0.00", al=WRAP)
                _celda(ws, r_pt, 6 + j, 0, "0.00", al=WRAP)
            elif pond.estructura == C.EST_CUMPLE_ADIC:
                _celda(ws, r_cum, 6 + j, f"=IF(AND({nc}=0,{pe}=0),{float(pond.pts_cumple)},0)", "0.00", al=WRAP)
                _celda(ws, r_adic, 6 + j, f"=MIN({sm},{float(pond.pts_adicionales_max)})", "0.00", al=WRAP)
                _celda(ws, r_pt, 6 + j, f"=ROUND({col}{r_cum}+{col}{r_adic},2)", "0.00", bold=True, al=WRAP)
            else:
                _celda(ws, r_cum, 6 + j, 0, "0.00", al=WRAP)
                _celda(ws, r_adic, 6 + j, 0, "0.00", al=WRAP)
                _celda(ws, r_pt, 6 + j, f"=ROUND({sm}*{float(pond.peso_tecnico)}/100,2)", "0.00", bold=True, al=WRAP)
            umbral = f',IF(AND({float(pond.umbral_tecnico)}>0,{sm}<{float(pond.umbral_tecnico)}),"DESCALIFICA","CONTINÚA")' if pond.estructura == C.EST_PUNTUADA else ',"CONTINÚA"'
            _celda(ws, r_est, 6 + j, f'=IF({nc}>0,"DESCALIFICA",IF({pe}>0,"PENDIENTE"{umbral}))', bold=True, al=WRAP)
            reg[("tec_estado", p.id, u.id)] = f"{q(S_TEC)}!${col}${r_est}"
            reg[("tec_punt", p.id, u.id)] = f"{q(S_TEC)}!${col}${r_pt}"
        _semaforo(ws, f"{L(6)}{base + 6}:{L(5 + len(props))}{base + 6}")
        fila = base + len(etiquetas) + 2
    ws.freeze_panes = "C6"


# ===================================================================== Económica
def _hoja_eco(wb, ctx, reg):
    ws = wb.create_sheet(S_ECO)
    cfg, res = ctx.cfg, ctx.res
    pond = cfg.ponderacion()
    _titulo(ws, ctx, "Evaluación Económica: revisión aritmética, márgenes de preferencia, precio ajustado y puntaje", 12)
    nom = {p.id: p.nombre for p in ctx.proponentes}
    fila = 6
    ws.cell(fila, 1, "A. Revisión aritmética (prevalece el precio unitario)").font = Font(bold=True, size=11)
    fila += 1
    _cab(ws, fila, ["N°", "Proponente", "Unidad / ítem", "Descripción", "Cantidad", "Precio unitario (Bs)", "Total declarado (Bs)", "Total corregido (Bs)", "Diferencia (Bs)"],
         [6, 30, 22, 38, 11, 15, 16, 16, 14])
    fila += 1
    lineas_ini = fila
    unid = {u.id: u for u in ctx.unidades}
    for p in ctx.proponentes:
        for l in p.ofertas:
            if (p.id, l.unidad_id) not in res.economica:
                continue
            _celda(ws, fila, 1, p.orden, al=WRAP)
            _celda(ws, fila, 2, p.nombre)
            _celda(ws, fila, 3, unid[l.unidad_id].descripcion if l.unidad_id in unid else "Total")
            _celda(ws, fila, 4, l.descripcion)
            _celda(ws, fila, 5, float(l.cantidad) if l.cantidad is not None else None, "#,##0.00")
            _celda(ws, fila, 6, float(l.precio_unitario) if l.precio_unitario is not None else None, "#,##0.00")
            _celda(ws, fila, 7, float(l.total) if l.total is not None else None, "#,##0.00")
            _celda(ws, fila, 8, f'=IF(AND(ISNUMBER(E{fila}),ISNUMBER(F{fila})),ROUND(E{fila}*F{fila},2),N(G{fila}))', "#,##0.00")
            _celda(ws, fila, 9, f"=H{fila}-N(G{fila})", "#,##0.00")
            fila += 1
    lineas_fin = max(fila - 1, lineas_ini)
    fila += 2
    ws.cell(fila, 1, "B. Precio evaluado, margen de preferencia y puntaje económico").font = Font(bold=True, size=11)
    fila += 1
    enc2 = ["N°", "Proponente", "Unidad / ítem", "Estado preliminar (V-1)", "Monto numeral (Bs)", "Monto literal (Bs)", "Monto declarado que prevalece (Bs)", "Total corregido (Σ líneas)",
            "Dif. numeral–literal", "Dif. aritmética", "Precio Referencial (Bs)", "Margen de preferencia", "Factor", "PRECIO AJUSTADO (Bs)", "Estado económico",
            "Estado técnico", "¿Habilitada?", "Precio ajustado mínimo (habilitadas)", f"PUNTAJE ECONÓMICO (máx. {float(pond.peso_economico):g})", "Observaciones"]
    _cab(ws, fila, enc2)
    for i, w in enumerate([6, 30, 22, 14, 15, 15, 18, 16, 11, 11, 16, 24, 8, 17, 15, 15, 11, 18, 16, 60], 1):
        ws.column_dimensions[L(i)].width = max(ws.column_dimensions[L(i)].width or 0, w)
    fila += 1
    ini = fila
    filas_unid: dict = {}
    for u in ctx.unidades:
        for p in ctx.proponentes:
            e = res.economica.get((p.id, u.id))
            if e is None:
                continue
            filas_unid.setdefault(u.id, []).append((p, e, fila))
            fila += 1
    fin = fila - 1
    for uid, items in filas_unid.items():
        for p, e, f in items:
            u = unid[uid]
            _celda(ws, f, 1, p.orden, al=WRAP)
            _celda(ws, f, 2, p.nombre, bold=True)
            _celda(ws, f, 3, u.descripcion)
            _celda(ws, f, 4, f"={reg[('prelim', p.id)]}", al=WRAP)
            _celda(ws, f, 5, float(e.total_numeral), "#,##0.00")
            _celda(ws, f, 6, float(e.total_literal) if e.total_literal is not None else None, "#,##0.00")
            decl = f"IF(ISNUMBER(F{f}),F{f},E{f})" if cfg.prevalece_literal else f"E{f}"
            _celda(ws, f, 7, f"={decl}", "#,##0.00")
            ref_u = unid[uid]
            _celda(ws, f, 8, f'=IF(COUNTIFS($B${lineas_ini}:$B${lineas_fin},$B{f},$C${lineas_ini}:$C${lineas_fin},$C{f})=0,G{f},'
                             f'SUMIFS($H${lineas_ini}:$H${lineas_fin},$B${lineas_ini}:$B${lineas_fin},$B{f},$C${lineas_ini}:$C${lineas_fin},$C{f}))', "#,##0.00")
            _celda(ws, f, 9, f"=IF(AND(ISNUMBER(F{f}),E{f}>0),ROUND(ABS(F{f}-E{f})/E{f},6),0)", "0.00%")
            hay_pu = any(l.unidad_id == uid and l.cantidad is not None and l.precio_unitario is not None for l in p.ofertas)
            _celda(ws, f, 10, f"=IF(G{f}>0,ROUND(ABS(H{f}-G{f})/G{f},6),0)" if hay_pu else 0, "0.00%")
            _celda(ws, f, 11, float(ref_u.precio_referencial), "#,##0.00")
            _celda(ws, f, 12, C.MARGENES[e.margen].nombre if e.margen else "—")
            _celda(ws, f, 13, float(e.factor), "0.00", al=WRAP)
            _celda(ws, f, 14, f"=ROUND(H{f}*M{f},2)", "#,##0.00", bold=True)
            _celda(ws, f, 15, f'=IF(OR(I{f}>{TOL},J{f}>{TOL},H{f}>K{f}),"DESCALIFICA","CONTINÚA")', bold=True, al=WRAP)
            tec = reg.get(("tec_estado", p.id, uid))
            _celda(ws, f, 16, f"={tec}" if tec else "N/E", al=WRAP)
            _celda(ws, f, 17, f'=IF(AND(D{f}="CONTINÚA",O{f}="CONTINÚA",P{f}="CONTINÚA"),"SÍ","NO")', al=WRAP)
            rng_h, rng_n, rng_u = f"$Q${ini}:$Q${fin}", f"$N${ini}:$N${fin}", f"$C${ini}:$C${fin}"
            _celda(ws, f, 18, None, "#,##0.00")
            # fórmula matricial (compatible con todas las versiones de Excel y LibreOffice): mínimo entre habilitadas de la misma unidad
            ws.cell(f, 18).value = ArrayFormula(f"R{f}", f'=MIN(IF(({rng_h}="SÍ")*({rng_u}=$C{f}),{rng_n}))')
            if cfg.metodo == C.CPTC and pond.peso_economico > 0:
                _celda(ws, f, 19, f'=IF(AND(Q{f}="SÍ",N{f}>0),ROUND(R{f}/N{f}*{float(pond.peso_economico)},2),0)', "0.00", bold=True, al=WRAP)
            else:
                _celda(ws, f, 19, 0, "0.00", al=WRAP)
            obs = [c.completo() for c in e.causales] + e.correcciones
            _celda(ws, f, 20, "; ".join(obs))
            ws.row_dimensions[f].height = 30
            reg[("eco", p.id, uid)] = {"ajustado": f"{q(S_ECO)}!$N${f}", "estado": f"{q(S_ECO)}!$O${f}", "hab": f"{q(S_ECO)}!$Q${f}",
                                      "punt": f"{q(S_ECO)}!$S${f}", "corr": f"{q(S_ECO)}!$H${f}", "tec": f"{q(S_ECO)}!$P${f}"}
    if fin >= ini:
        _semaforo(ws, f"O{ini}:Q{fin}")
        _semaforo(ws, f"D{ini}:D{fin}")
    ws.cell(fin + 2, 1, ("Puntaje económico = peso económico × (precio ajustado mínimo de las propuestas habilitadas ÷ precio ajustado de la propuesta). "
                         "Precio ajustado = precio corregido × factor del margen de preferencia aplicable. Se adjudica por el monto OFERTADO (corregido), no por el ajustado.")).font = Font(size=8, italic=True)
    ws.freeze_panes = "C6"


# ===================================================================== Resumen
def _hoja_resumen(wb, ctx, reg):
    ws = wb.create_sheet(S_RES)
    cfg, res = ctx.cfg, ctx.res
    pond = cfg.ponderacion()
    _titulo(ws, ctx, "Resumen de Evaluación – Puntajes y Orden de Prelación", 10)
    fila = 6
    for u in ctx.unidades:
        ws.cell(fila, 1, f"{u.descripcion}").font = Font(bold=True, size=11)
        fila += 1
        _cab(ws, fila, ["Orden", "Proponente", "Estado preliminar", "Estado económico", "Estado técnico", "Precio corregido (Bs)", "Precio ajustado (Bs)", "Puntaje económico",
                        "Puntaje técnico", "PUNTAJE TOTAL", "¿Habilitada?", "ESTADO FINAL", "Observaciones"], [8, 32, 16, 16, 16, 16, 16, 12, 12, 13, 11, 18, 70])
        fila += 1
        ini = fila
        filas = [f for f in res.resumen if f.unidad_id == u.id]
        fin = ini + len(filas) - 1
        for f_ in sorted(filas, key=lambda x: (x.orden is None, x.orden or 0, x.nombre)):
            r = fila
            pid = f_.proponente_id
            ref = reg.get(("eco", pid, u.id))
            _celda(ws, r, 2, f_.nombre, bold=True)
            _celda(ws, r, 3, f"={reg[('prelim', pid)]}", al=WRAP)
            if ref:
                _celda(ws, r, 4, f"={ref['estado']}", al=WRAP)
                _celda(ws, r, 5, f"={ref['tec']}", al=WRAP)
                _celda(ws, r, 6, f"={ref['corr']}", "#,##0.00")
                _celda(ws, r, 7, f"={ref['ajustado']}", "#,##0.00")
                _celda(ws, r, 8, f"={ref['punt']}", "0.00", al=WRAP)
                pt = reg.get(("tec_punt", pid, u.id))
                _celda(ws, r, 9, f"={pt}" if pt else 0, "0.00", al=WRAP)
                if cfg.metodo == C.CPTC:
                    tot = f"=H{r}+I{r}"
                elif cfg.metodo in (C.CAL, C.PF):
                    tot = f"=ROUND(I{r}*100/{float(pond.peso_tecnico)},2)" if pond.peso_tecnico not in (0, 100) else f"=I{r}"
                else:
                    tot = "—"
                _celda(ws, r, 10, tot, "0.00", bold=True, al=WRAP)
                _celda(ws, r, 11, f"={ref['hab']}", al=WRAP)
            else:
                for c in (4, 5):
                    _celda(ws, r, c, "N/E", al=WRAP)
                for c in (6, 7, 8, 9):
                    _celda(ws, r, c, 0, "0.00", al=WRAP)
                _celda(ws, r, 10, "—", al=WRAP)
                _celda(ws, r, 11, "NO", al=WRAP)
            rg_h, rg_t, rg_a = f"$K${ini}:$K${fin}", f"$J${ini}:$J${fin}", f"$G${ini}:$G${fin}"
            if cfg.metodo in (C.PEMB, C.MC):
                ordf = f'=IF(K{r}="SÍ",COUNTIFS({rg_h},"SÍ",{rg_a},"<"&G{r})+1,"—")'
            else:
                ordf = (f'=IF(K{r}="SÍ",COUNTIFS({rg_h},"SÍ",{rg_t},">"&J{r})+COUNTIFS({rg_h},"SÍ",{rg_t},J{r},{rg_a},"<"&G{r})+1,"—")')
            _celda(ws, r, 1, ordf, al=WRAP, bold=True)
            _celda(ws, r, 12, f'=IF(K{r}="SÍ","HABILITADA",IF(OR(C{r}="DESCALIFICA",D{r}="DESCALIFICA",E{r}="DESCALIFICA"),"DESCALIFICA",IF(E{r}="PENDIENTE","PENDIENTE","N/E")))',
                   bold=True, al=WRAP)
            _celda(ws, r, 13, f_.motivo)
            ws.row_dimensions[r].height = 30
            fila += 1
        if filas:
            _semaforo(ws, f"C{ini}:E{fin}")
            _semaforo(ws, f"K{ini}:L{fin}")
        d = next((x for x in res.decisiones if x.unidad_id == u.id), None)
        fila += 1
        if d:
            if d.tipo == E.ADJUDICAR:
                txt = f"RECOMENDACIÓN: ADJUDICAR a {d.proponente} por Bs {float(d.monto):,.2f}{' · plazo ' + d.plazo if d.plazo else ''}. {d.fundamento}"
            elif d.tipo == E.DESIERTA:
                txt = f"RECOMENDACIÓN: DECLARAR DESIERTA. {d.fundamento}"
            else:
                txt = f"EVALUACIÓN PENDIENTE: {d.fundamento}"
            c = ws.cell(fila, 1, txt)
            c.font = Font(bold=True, size=10, color="1F3864")
            ws.merge_cells(start_row=fila, start_column=1, end_row=fila, end_column=13)
            c.alignment = WRAPL
            ws.row_dimensions[fila].height = 34
        fila += 3
    ws.freeze_panes = "C6"
