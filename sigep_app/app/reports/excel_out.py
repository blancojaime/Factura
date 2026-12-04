"""Exportaciones a Excel (xlsxwriter): tablas planas tipadas y cuadros anexos con fórmulas dinámicas.

Tablas planas: sin celdas combinadas, cabecera en la fila 1, filtros activados, panel congelado y tipos estrictos
(texto para códigos/partidas, fecha para fechas, número para importes). Los importes se guardan como números con
formato '#,##0.00': Excel los muestra con el separador de la configuración regional (en Bolivia: 1.250.430,50).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import xlsxwriter

from app.reports.extras import etiqueta_mes
from app.reports.indicadores import Indicadores, fecha_larga

# (columna_df, encabezado, tipo, ancho)   tipo: text | int | money | date | datetime | pct
SPEC_EJECUCION = [
    ("entidad", "Entidad", "text", 9), ("da", "DA", "text", 6), ("ue", "UE", "text", 6),
    ("prg", "PRG", "text", 7), ("desc_programa", "Denominación del Programa", "text", 38), ("pry", "PRY", "text", 16), ("act", "ACT", "text", 7),
    ("cat_prg", "Cat. Prog. (PRG.PRY.ACT)", "text", 22), ("desc_cat_prg", "Descripción de la Apertura Programática", "text", 48),
    ("fte", "Fte.", "text", 6), ("desc_fte", "Denominación de la Fuente", "text", 30), ("org", "Org.", "text", 6), ("desc_org", "Denominación del Organismo", "text", 30),
    ("objeto", "Partida (Objeto)", "text", 11), ("desc_objeto", "Descripción de la Partida", "text", 44),
    ("grupo_gasto", "Grupo de Gasto", "text", 8),
    ("pres_inicial", "Presupuesto Inicial", "money", 16), ("mod_aprobadas", "Modificaciones", "money", 16),
    ("pres_vigente", "Presupuesto Vigente", "money", 16), ("preventivo", "Preventivo", "money", 16),
    ("compromiso", "Compromiso", "money", 16), ("devengado", "Devengado", "money", 16), ("pagado", "Pagado", "money", 16),
    ("saldo_por_pagar", "Saldo por Pagar", "money", 16), ("saldo_devengar", "Saldo por Devengar", "money", 16),
    ("porcentaje", "% Ejecución (SIGEP)", "pct", 12)]

SPEC_INTEGRAL = [
    ("origen_registro", "Origen del Registro", "text", 18), ("estado_conciliacion", "Estado de Conciliación", "text", 40),
    ("tipo_mov", "Tipo Movimiento", "text", 12), ("regularizacion", "Regularización", "text", 8),
    ("clave_c31", "Clave C-31 (Prev.Com.Dev.Pag.Sec.SIP)", "text", 20),
    ("n_prev", "Nº Prev.", "int", 8), ("n_com", "Nº Com.", "int", 8), ("n_dev", "Nº Dev.", "int", 8), ("n_pag", "Nº Pag.", "int", 8),
    ("n_sec", "Nº Sec.", "int", 8), ("n_sip", "Nº SIP", "int", 8),
    ("sist", "Sistema", "text", 8), ("estado_doc", "Estado SIGEP", "text", 13), ("tipo_doc", "Tipo Doc.", "text", 8),
    ("nro_doc", "Nº Doc. (Hoja de Ruta)", "text", 12), ("nro_pago", "Nº de Pago (R9)", "text", 12),
    ("fecha_aprobacion", "Fecha Aprobación", "datetime", 18), ("fecha_firma", "Fecha Firma", "datetime", 18),
    ("resumen", "Resumen / Glosa del Documento", "text", 60),
    ("fte", "Fte.", "text", 6), ("desc_fte", "Denominación de la Fuente", "text", 30), ("org", "Org.", "text", 6), ("desc_org", "Denominación del Organismo", "text", 30),
    ("banco", "Banco", "text", 8), ("cuenta", "Cuenta", "text", 16),
    ("libreta", "Nº Libreta", "text", 14), ("libreta_descripcion", "Denominación de la Libreta", "text", 34),
    ("ue", "UE", "text", 6), ("prg", "PRG", "text", 7), ("desc_programa", "Denominación del Programa", "text", 36), ("pry", "PRY (código completo)", "text", 18), ("act", "ACT", "text", 7),
    ("cat_prg", "Cat. Prog. (PRG.PRY.ACT)", "text", 24), ("desc_cat_prg", "Denominación de la Apertura Programática (Proyecto/Actividad)", "text", 52),
    ("pry_r9", "PRY según R9 (truncado por SIGEP)", "text", 14), ("cat_prg_origen", "Cómo se obtuvo el PRY completo", "text", 18),
    ("objeto", "Partida", "text", 10), ("desc_objeto", "Descripción de la Partida", "text", 36), ("grupo_gasto", "Grupo", "text", 7),
    ("ent_trans", "Ent. Trans.", "text", 9),
    ("imp_preventivo", "Importe Preventivo", "money", 16), ("imp_compromiso", "Importe Compromiso", "money", 16),
    ("imp_devengado", "Importe Devengado", "money", 16), ("imp_pago", "Importe Pago", "money", 16),
    ("total_autorizado", "Total Autorizado Doc.", "money", 16),
    ("medio_pago", "Medio de Pago", "text", 18), ("nro_cheque", "Nº Cheque / otro medio (R9)", "text", 14), ("nro_transferencia", "Nº Transferencia SIGEP (R10)", "text", 16),
    ("ck_nro_cheque", "Cheque · Nº Cheque (R8)", "text", 16), ("ck_nro_recibo", "Cheque · Nº Recibo (R8)", "text", 14),
    ("ck_fecha_entregado", "Cheque · Fecha Entregado (R8)", "date", 14), ("ck_fecha_conciliacion", "Cheque · Fecha Conciliación (R8)", "date", 14),
    ("ck_estado", "Cheque · Estado (R8)", "text", 14),
    ("cruce_metodo", "Método de Cruce", "text", 11), ("tes_nro_cbte", "Tesorería · Nro. Cbte.", "text", 16),
    ("tes_formulario", "Tesorería · Form", "text", 7), ("tes_nro_pago", "Tesorería · Nro. Pago (Transf. SIGEP)", "text", 14),
    ("tes_correlativo", "Tesorería · Correlativo", "text", 12), ("tes_beneficiario", "Beneficiario", "text", 36),
    ("tes_tipo_doc_id", "Tipo Doc. Identidad", "text", 8), ("tes_documento", "CI / NIT", "text", 14),
    ("tes_cta_acreditar", "Cuenta del Beneficiario", "text", 18), ("tes_cod_banco", "Cód. Banco", "text", 8),
    ("tes_cuenta_origen", "Cuenta de Origen", "text", 16), ("tes_fecha_pago", "Fecha de Pago", "date", 12),
    ("tes_fecha_confirmacion", "Fecha Confirmación", "date", 12), ("tes_estado", "Estado Tesorería", "text", 13),
    ("tes_total_autorizado", "Tesorería · Total Autorizado", "money", 16), ("tes_total_liquido", "Tesorería · Total Líquido", "money", 16),
    ("dif_monto_vs_r9", "Dif. Monto R10 vs R9", "money", 14), ("tes_glosa", "Glosa de Pago (Tesorería)", "text", 60)]

SPEC_R10 = [
    ("pagina", "Página PDF", "int", 8), ("da", "D.A.", "text", 30), ("tipo_formulario", "Tipo Formulario", "text", 26),
    ("formulario", "Form", "text", 6), ("nro_cbte", "Nro. Cbte. (original)", "text", 16), ("nro_cbte_norm", "Nro. Cbte. normalizado", "text", 16),
    ("tipo_cbte", "Tipo de Comprobante", "text", 11), ("clave_c31", "Clave C-31", "text", 16),
    ("n_prev", "Nº Prev.", "int", 8), ("n_com", "Nº Com.", "int", 8), ("n_dev", "Nº Dev.", "int", 8), ("n_pag", "Nº Pag.", "int", 8),
    ("n_sec", "Nº Sec.", "int", 8), ("n_sip", "Nº SIP", "int", 8), ("es_sip", "Es SIP", "text", 7),
    ("cod_banco", "Cód. Banco", "text", 8), ("cuenta_origen", "Cuenta Origen", "text", 16), ("nro_pago", "Nro. Pago", "text", 12),
    ("correlativo", "Correlativo", "text", 12), ("tipo_doc_id", "Tipo Doc.", "text", 7), ("documento", "Documento (CI/NIT)", "text", 14),
    ("nro_acreedor", "Nro. Acreedor", "text", 12), ("beneficiario", "Nombre o Razón Social", "text", 38),
    ("cta_acreditar", "Cta. a Acreditar", "text", 18), ("glosa", "Glosa", "text", 70),
    ("fecha_gen_pago", "Fecha Gen. Pago", "date", 12), ("fecha_anulacion", "Fecha Anulación", "date", 12),
    ("fecha_confirmacion", "Fecha Confirmación", "date", 12), ("fecha_estado", "Fecha Estado", "date", 12),
    ("total_autorizado", "Total Autorizado", "money", 16), ("total_liquido", "Total Líquido", "money", 16),
    ("sin", "SIN", "text", 5), ("estado", "Estado", "text", 14)]


SPEC_CHEQUES = [
    ("grupo", "Grupo (ACR / EGA / PLA)", "text", 10), ("c31_original", "Nro. Doc. Origen / C-31 (R8)", "text", 22), ("clave_c31", "Clave C-31 normalizada", "text", 20),
    ("partida", "Partida / Concepto", "text", 12), ("nro_cheque", "Nº Cheque", "text", 14), ("nro_recibo", "Nº Recibo", "text", 14),
    ("beneficiario", "Beneficiario", "text", 36), ("fecha_emision", "Fecha de Emisión", "date", 12), ("fecha_entregado", "Fecha Entregado", "date", 12),
    ("fecha_conciliacion", "Fecha Conciliación", "date", 12), ("estado", "Estado del Cheque", "text", 16), ("importe", "Importe", "money", 16),
    ("documento", "CI / NIT", "text", 12), ("nro_sigep", "Nro SIGEP", "text", 10), ("nro_pago", "Nro Pago (planillas)", "text", 12), ("modalidad", "Tipo planilla / modalidad", "text", 30),
    ("fecha_impreso", "Fecha Impreso", "date", 12), ("fecha_anulado", "Fecha Anulado/Cancelado", "date", 12), ("glosa", "Glosa (R8)", "text", 50),
    ("relacion", "Relación con el Reporte 9", "text", 32), ("cat_prg", "Cat. Prog. (PRG.PRY.ACT)", "text", 22), ("desc_cat_prg", "Apertura Programática", "text", 44),
    ("objeto", "Partida (R9)", "text", 10), ("fte", "Fte.", "text", 6), ("org", "Org.", "text", 6), ("imp_pago_r9", "Importe Pago R9", "money", 16),
    ("glosa_r9", "Glosa del C-31 (R9)", "text", 60)]


def _formats(wb):
    base = {"font_name": "Calibri", "font_size": 10}
    return {
        "head": wb.add_format({**base, "bold": True, "bg_color": "#1F3864", "font_color": "#FFFFFF", "text_wrap": True, "valign": "vcenter", "align": "center", "border": 1}),
        "text": wb.add_format({**base, "num_format": "@"}),
        "int": wb.add_format({**base, "num_format": "0"}),
        "money": wb.add_format({**base, "num_format": "#,##0.00"}),
        "pct": wb.add_format({**base, "num_format": "0.00"}),
        "date": wb.add_format({**base, "num_format": "dd/mm/yyyy"}),
        "datetime": wb.add_format({**base, "num_format": "dd/mm/yyyy hh:mm:ss"}),
    }


def _cell(ws, r, c, v, kind, fm):
    if v is None or (isinstance(v, float) and np.isnan(v)) or v is pd.NaT or (not isinstance(v, (str, bytes)) and pd.isna(v)):
        ws.write_blank(r, c, None, fm[kind]); return
    if kind == "text":
        ws.write_string(r, c, str(v), fm["text"])
    elif kind == "int":
        ws.write_number(r, c, int(v), fm["int"])
    elif kind in ("money", "pct"):
        ws.write_number(r, c, float(v), fm[kind])
    else:
        ws.write_datetime(r, c, pd.Timestamp(v).to_pydatetime(), fm[kind])


def write_flat(path: str | Path, df: pd.DataFrame, spec: list, sheet: str = "Datos") -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb = xlsxwriter.Workbook(str(path), {"nan_inf_to_errors": True})
    fm = _formats(wb)
    ws = wb.add_worksheet(sheet[:31])
    cols = [s for s in spec if s[0] in df.columns]
    ws.set_row(0, 32)
    for j, (_, head, kind, width) in enumerate(cols):
        ws.write_string(0, j, head, fm["head"])
        ws.set_column(j, j, width)
    for j, (col, _, kind, _) in enumerate(cols):
        vals = df[col].tolist()
        if col == "es_sip":
            vals = ["SI" if bool(v) else "NO" for v in vals]
        for i, v in enumerate(vals, start=1):
            _cell(ws, i, j, v, kind, fm)
    ws.autofilter(0, 0, max(len(df), 1), len(cols) - 1)
    ws.freeze_panes(1, 0)
    wb.close()
    return path


# ----------------------------------------------------------------------------------------- anexos con fórmulas
def _tabla(wb, ws, fm, top, titulo, df, cols, total=True):
    """Tabla de resumen con encabezado, filas, fila TOTAL con =SUMA(...) y porcentajes como fórmulas (=SI.ERROR).
    cols: lista de (campo, encabezado, kind, ancho)  kind: text|money|pct_dev|pct_pag_dev|pct_pag_vig|saldo_dev|saldo_pag"""
    ws.write_string(top, 0, titulo, fm["titulo"])
    h = top + 1
    for j, (_, head, _, w) in enumerate(cols):
        ws.write_string(h, j, head, fm["head"])
        ws.set_column(j, j, w)
    idx = {c[0]: j for j, c in enumerate(cols)}

    def L(j):
        return xlsxwriter.utility.xl_col_to_name(j)
    first = h + 1
    last = h + len(df)
    for i, row in enumerate(df.itertuples(index=False), start=first):
        rec = dict(zip(df.columns, row))
        r_excel = i + 1
        for j, (f, _, kind, _) in enumerate(cols):
            if kind == "text":
                ws.write_string(i, j, "" if rec.get(f) is None else str(rec.get(f)), fm["text"])
            elif kind == "money":
                ws.write_number(i, j, float(rec.get(f) or 0.0), fm["money"])
            else:
                _formula(ws, i, j, kind, r_excel, idx, L, rec, fm)
    tot_row = last + 1
    if total and len(df):
        ws.write_string(tot_row, 0, "TOTAL", fm["tot_text"])
        sums = {}
        for j, (f, _, kind, _) in enumerate(cols):
            if j == 0:
                continue
            if kind == "money":
                v = float(df[f].sum())
                sums[f] = v
                ws.write_formula(tot_row, j, f"=SUM({L(j)}{first + 1}:{L(j)}{last + 1})", fm["tot_money"], v)
            elif kind != "text":
                _formula(ws, tot_row, j, kind, tot_row + 1, idx, L, sums, fm, total=True)
            else:
                ws.write_string(tot_row, j, "", fm["tot_text"])
    ws.autofilter(h, 0, max(last, h), len(cols) - 1)
    return tot_row + 3


def _formula(ws, i, j, kind, r, idx, L, rec, fm, total=False):
    """Porcentajes y saldos como fórmulas vivas."""
    def ref(f):
        return f"{L(idx[f])}{r}"
    fmt = fm["tot_pct"] if total else fm["pct"]
    fmm = fm["tot_money"] if total else fm["money"]
    g = (lambda k: rec.get(k, 0.0) or 0.0)
    if kind == "pct_dev":
        v = 100 * g("devengado") / g("pres_vigente") if g("pres_vigente") else 0
        ws.write_formula(i, j, f"=IFERROR({ref('devengado')}/{ref('pres_vigente')}*100,0)", fmt, v)
    elif kind == "pct_pag_dev":
        v = 100 * g("pagado") / g("devengado") if g("devengado") else 0
        ws.write_formula(i, j, f"=IFERROR({ref('pagado')}/{ref('devengado')}*100,0)", fmt, v)
    elif kind == "pct_pag_vig":
        v = 100 * g("pagado") / g("pres_vigente") if g("pres_vigente") else 0
        ws.write_formula(i, j, f"=IFERROR({ref('pagado')}/{ref('pres_vigente')}*100,0)", fmt, v)
    elif kind == "saldo_dev":
        ws.write_formula(i, j, f"={ref('pres_vigente')}-{ref('devengado')}", fmm, g("pres_vigente") - g("devengado"))
    elif kind == "saldo_pag":
        ws.write_formula(i, j, f"={ref('devengado')}-{ref('pagado')}", fmm, g("devengado") - g("pagado"))


MONEY5 = [("pres_inicial", "Presupuesto Inicial", "money", 16), ("mod_aprobadas", "Modificaciones", "money", 15),
          ("pres_vigente", "Presupuesto Vigente", "money", 16), ("preventivo", "Preventivo", "money", 15), ("compromiso", "Compromiso", "money", 15),
          ("devengado", "Devengado", "money", 16), ("pagado", "Pagado", "money", 16)]
PCTS = [("sd", "Saldo por Devengar", "saldo_dev", 16), ("sp", "Saldo por Pagar", "saldo_pag", 15),
        ("p1", "% Devengado / Vigente", "pct_dev", 12), ("p2", "% Pagado / Devengado", "pct_pag_dev", 12), ("p3", "% Pagado / Vigente", "pct_pag_vig", 12)]


def _hoja_lista(wb, fm, nombre, titulo, df, cols, sumas=()):
    """Hoja con lista de registros (texto/fecha/dinero) y fila TOTAL con =SUMA para las columnas indicadas."""
    ws = wb.add_worksheet(nombre[:31])
    ws.write_string(0, 0, titulo, fm["titulo"])
    for j, (f, h_, k, w) in enumerate(cols):
        ws.write_string(2, j, h_, fm["head"]); ws.set_column(j, j, w)
    ws.set_row(2, 30)
    for i, rec in enumerate(df.to_dict("records"), start=3):
        for j, (f, _, k, _) in enumerate(cols):
            v = rec.get(f)
            if v is None or (isinstance(v, float) and np.isnan(v)) or v is pd.NaT:
                ws.write_blank(i, j, None, fm["text"]); continue
            if k == "money":
                ws.write_number(i, j, float(v), fm["money"])
            elif k == "date":
                ws.write_datetime(i, j, pd.Timestamp(v).to_pydatetime(), fm["date"])
            else:
                ws.write_string(i, j, str(v), fm["text"])
    n = len(df) + 3
    if len(df):
        ws.write_string(n, 0, "TOTAL", fm["tot_text"])
        for j, (f, _, k, _) in enumerate(cols):
            if f in sumas:
                L = xlsxwriter.utility.xl_col_to_name(j)
                ws.write_formula(n, j, f"=SUM({L}4:{L}{n})", fm["tot_money"], float(df[f].fillna(0).sum()))
        ws.autofilter(2, 0, n - 1, len(cols) - 1)
    ws.freeze_panes(3, 0)
    return ws


def _hoja_agrupada(wb, fm, nombre, titulo, df, grupo, cols, sumas=(), nota=""):
    """Tabla plana con SUBTOTALES por grupo (=SUBTOTAL(9,…)) y TOTAL GENERAL. Las columnas de tipo «retenido»/«saldo_*» son fórmulas vivas.
    cols: (campo, encabezado, tipo, ancho)  tipo: text | date | money | retenido | saldo_comprometer | saldo_devengar | saldo_pagar"""
    ws = wb.add_worksheet(nombre[:31])
    ws.write_string(0, 0, titulo, fm["titulo"])
    if nota:
        ws.write_string(1, 0, nota, fm["sub"])
    ws.set_row(3, 32)
    for j, (f, h_, k, w) in enumerate(cols):
        ws.write_string(3, j, h_, fm["head"]); ws.set_column(j, j, w)
    idx = {c[0]: j for j, c in enumerate(cols)}
    L = xlsxwriter.utility.xl_col_to_name

    def formula(kind, r):
        c = lambda f: f"{L(idx[f])}{r}"                      # noqa: E731
        if kind == "retenido":
            return f"={c('total_autorizado')}-{c('liquido')}"
        if kind == "saldo_comprometer":
            return f"={c('preventivo')}-{c('comprometido')}"
        if kind == "saldo_devengar":
            return f"=IF({c('comprometido')}<>0,{c('comprometido')},{c('preventivo')})-{c('devengado')}"
        if kind == "saldo_pagar":
            return f"={c('devengado')}-{c('pagado')}"
        return None
    fila = 4
    d = df.reset_index(drop=True)
    text_cols = [j for j, c in enumerate(cols) if c[2] not in ("money", "retenido", "saldo_comprometer", "saldo_devengar", "saldo_pagar")]
    for gval, g in d.groupby(grupo, sort=False):
        ini = fila
        for rec in g.to_dict("records"):
            for j, (f, _, k, _) in enumerate(cols):
                v = rec.get(f)
                if k in ("retenido", "saldo_comprometer", "saldo_devengar", "saldo_pagar"):
                    ws.write_formula(fila, j, formula(k, fila + 1), fm["money"], float(v or 0.0))
                elif v is None or (isinstance(v, float) and np.isnan(v)) or v is pd.NaT:
                    ws.write_blank(fila, j, None, fm["text"])
                elif k == "money":
                    ws.write_number(fila, j, float(v), fm["money"])
                elif k == "date":
                    ws.write_datetime(fila, j, pd.Timestamp(v).to_pydatetime(), fm["date"])
                else:
                    ws.write_string(fila, j, str(v), fm["text"])
            fila += 1
        fin = fila - 1
        ws.write_string(fila, 0, f"Subtotal · {gval}"[:80], fm["sub_text"])
        for j in range(1, len(cols)):
            if cols[j][0] in sumas:
                ws.write_formula(fila, j, f"=SUBTOTAL(9,{L(j)}{ini + 1}:{L(j)}{fin + 1})", fm["sub_money"], float(g[cols[j][0]].fillna(0).sum()))
            else:
                ws.write_blank(fila, j, None, fm["sub_text"])
        fila += 1
    if len(d):
        ws.write_string(fila, 0, "TOTAL GENERAL", fm["tot_text"])
        for j in range(1, len(cols)):
            if cols[j][0] in sumas:
                ws.write_formula(fila, j, f"=SUBTOTAL(9,{L(j)}5:{L(j)}{fila})", fm["tot_money"], float(d[cols[j][0]].fillna(0).sum()))
            else:
                ws.write_blank(fila, j, None, fm["tot_text"])
    ws.autofilter(3, 0, max(fila - 1, 3), len(cols) - 1)
    ws.freeze_panes(4, 1)
    return ws


def write_anexos(path: str | Path, ind: Indicadores, entidad: dict) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb = xlsxwriter.Workbook(str(path), {"nan_inf_to_errors": True})
    fm = _formats(wb)
    b = {"font_name": "Calibri", "font_size": 10}
    fm["titulo"] = wb.add_format({**b, "bold": True, "font_size": 13, "font_color": "#1F3864"})
    fm["sub"] = wb.add_format({**b, "italic": True, "font_color": "#555555"})
    fm["tot_text"] = wb.add_format({**b, "bold": True, "bg_color": "#D9E1F2", "top": 1})
    fm["tot_money"] = wb.add_format({**b, "bold": True, "bg_color": "#D9E1F2", "top": 1, "num_format": "#,##0.00"})
    fm["sub_text"] = wb.add_format({**b, "bold": True, "bg_color": "#EEF3FA", "top": 1, "italic": True})
    fm["sub_money"] = wb.add_format({**b, "bold": True, "bg_color": "#EEF3FA", "top": 1, "italic": True, "num_format": "#,##0.00"})
    fm["tot_pct"] = wb.add_format({**b, "bold": True, "bg_color": "#D9E1F2", "top": 1, "num_format": "0.00"})

    def hoja(nombre, titulo, df, cols, extra=None):
        ws = wb.add_worksheet(nombre[:31])
        ws.write_string(0, 0, entidad.get("nombre") or "Entidad", fm["titulo"])
        ws.write_string(1, 0, f"{titulo} · Gestión {ind.gestion} · al {fecha_larga(ind.fecha_corte)} · Importes en Bolivianos", fm["sub"])
        ws.set_row(3, 30)
        _tabla(wb, ws, fm, 2, "", df, cols)
        ws.freeze_panes(4, 1)
        return ws

    # --- Resumen global
    ws = wb.add_worksheet("Resumen")
    ws.write_string(0, 0, entidad.get("nombre") or "Entidad", fm["titulo"])
    ws.write_string(1, 0, f"Resumen de ejecución presupuestaria · Gestión {ind.gestion} · al {fecha_larga(ind.fecha_corte)}", fm["sub"])
    t = ind.totales
    rows = [("Presupuesto Inicial", "pres_inicial"), ("Modificaciones Aprobadas", "mod_aprobadas"), ("Presupuesto Vigente", "pres_vigente"),
            ("Preventivo", "preventivo"), ("Compromiso", "compromiso"), ("Devengado", "devengado"), ("Pagado", "pagado")]
    ws.write_string(3, 0, "Concepto", fm["head"]); ws.write_string(3, 1, "Importe (Bs)", fm["head"])
    ws.set_column(0, 0, 36); ws.set_column(1, 1, 20)
    for i, (lab, k) in enumerate(rows, start=4):
        ws.write_string(i, 0, lab, fm["text"]); ws.write_number(i, 1, t[k], fm["money"])
    # filas Excel: Inicial=5, Mod=6, Vigente=7, Prev=8, Comp=9, Dev=10, Pag=11
    ws.write_string(11, 0, "Saldo por Devengar", fm["text"]); ws.write_formula(11, 1, "=B7-B10", fm["money"], t["saldo_devengar"])
    ws.write_string(12, 0, "Saldo por Pagar (Devengado − Pagado)", fm["text"]); ws.write_formula(12, 1, "=B10-B11", fm["money"], t["saldo_por_pagar"])
    ws.write_string(13, 0, "% Devengado / Vigente", fm["text"]); ws.write_formula(13, 1, "=IFERROR(B10/B7*100,0)", fm["pct"], t["pct_dev"])
    ws.write_string(14, 0, "% Pagado / Devengado", fm["text"]); ws.write_formula(14, 1, "=IFERROR(B11/B10*100,0)", fm["pct"], t["pct_pag_dev"])
    ws.write_string(15, 0, "% Pagado / Vigente", fm["text"]); ws.write_formula(15, 1, "=IFERROR(B11/B7*100,0)", fm["pct"], t["pct_pag_vig"])
    ws.write_formula(16, 1, "=B6", fm["money"], t["mod_aprobadas"]); ws.write_string(16, 0, "Control: Inicial + Modificaciones − Vigente", fm["sub"])
    ws.write_formula(16, 1, "=B5+B6-B7", fm["money"], t["pres_inicial"] + t["mod_aprobadas"] - t["pres_vigente"])

    cat = ind.por_cat.copy()
    cat["cat_prg_d"] = cat["cat_prg"]
    hoja("Por Cat. Programática", "Ejecución por Categoría Programática", cat,
         [("cat_prg", "Cat. Prog.", "text", 12), ("desc_cat_prg", "Descripción Programática", "text", 55)] + MONEY5 + PCTS)
    if len(ind.por_programa):
        hoja("Por Programa", "Ejecución por Programa Presupuestario", ind.por_programa,
             [("programa", "Programa", "text", 9), ("desc_programa", "Denominación del Programa", "text", 50)] + MONEY5 + PCTS)
    hoja("Cat x Fte-Org", "Ejecución por Categoría Programática, Fuente y Organismo", ind.cat_fte_org,
         [("cat_prg", "PRG.PRY.ACT", "text", 22), ("desc_cat_prg", "Apertura programática", "text", 40), ("fte", "Fte.", "text", 6), ("desc_fte", "Denominación Fuente", "text", 24),
          ("org", "Org.", "text", 6), ("desc_org", "Denominación Organismo", "text", 24)] + MONEY5 + PCTS)
    hoja("Por Fuente-Organismo", "Ejecución por Fuente y Organismo", ind.por_fuente_org,
         [("fte", "Fte.", "text", 7), ("org", "Org.", "text", 7), ("nombre", "Descripción", "text", 45)] + MONEY5 + PCTS)
    hoja("Por Grupo de Gasto", "Ejecución por Grupo de Gasto", ind.por_grupo,
         [("grupo_gasto", "Grupo", "text", 8), ("nombre", "Descripción del Grupo", "text", 48)] + MONEY5 + PCTS)
    hoja("Cat.Prog x Partida", "Ejecución por Estructura Programática y Partida", ind.cat_partida.sort_values(["cat_prg", "objeto"]),
         [("cat_prg", "Cat. Prog.", "text", 12), ("desc_cat_prg", "Descripción Programática", "text", 42),
          ("objeto", "Partida", "text", 10), ("desc_objeto", "Descripción Partida", "text", 40)] + MONEY5 + PCTS)
    hoja("Por Partida", "Ejecución por Partida (Objeto del Gasto)", ind.por_partida,
         [("objeto", "Partida", "text", 10), ("desc_objeto", "Descripción", "text", 55)] + MONEY5 + PCTS)

    # --- Detalle completo por C-31
    if len(ind.detalle):
        _hoja_lista(wb, fm, "Detalle C-31", f"Ejecución detallada por comprobante C-31 · al {fecha_larga(ind.fecha_corte)}", ind.detalle,
                    [("prg", "PRG", "text", 7), ("desc_programa", "Denominación del Programa", "text", 30), ("cat_prg", "PRG.PRY.ACT", "text", 22), ("desc_cat_prg", "Apertura programática", "text", 36),
                     ("clave_c31", "C-31 (Prev.Com.Dev.Pag.Sec.SIP)", "text", 18), ("fecha", "Fecha", "date", 11), ("objeto", "Partida", "text", 9), ("desc_objeto", "Descripción Partida", "text", 28),
                     ("fte", "Fte.", "text", 6), ("org", "Org.", "text", 6), ("glosa", "Glosa", "text", 60), ("tes_beneficiario", "Beneficiario", "text", 30), ("medio_pago", "Medio de pago", "text", 16),
                     ("nro_cheque", "Nº Cheque", "text", 12), ("ck_nro_recibo", "Nº Recibo", "text", 12), ("ck_fecha_entregado", "Fecha Entregado", "date", 12),
                     ("ck_fecha_conciliacion", "Fecha Conciliación", "date", 12), ("ck_estado", "Estado Cheque", "text", 13),
                     ("nro_transferencia", "Nº Transferencia", "text", 14), ("imp_devengado", "Devengado", "money", 15), ("imp_pago", "Pagado", "money", 15)],
                    sumas=("imp_devengado", "imp_pago"))

    # --- Planillas (R10 tipo Planilla) agrupadas por Nombre o Razón Social, con subtotales
    if len(ind.planillas):
        pl = ind.planillas.copy()
        pl["mes_txt"] = pl["mes_planilla"].map(etiqueta_mes)
        _hoja_agrupada(wb, fm, "Planillas", f"Planillas de pago (Reporte 10, Tipo «Planilla») por Nombre o Razón Social · al {fecha_larga(ind.fecha_corte)}", pl, "beneficiario",
                       [("beneficiario", "Nombre o Razón Social", "text", 38), ("documento", "CI / NIT", "text", 13), ("mes_txt", "Mes de la planilla", "text", 16),
                        ("fecha_pago", "Fecha de pago", "date", 12), ("nro_pago", "Nro. Pago", "text", 12), ("nro_cbte", "Nro. Cbte.", "text", 11), ("estado", "Estado", "text", 13),
                        ("glosa", "Glosa", "text", 60), ("total_autorizado", "Total Aprobado", "money", 16), ("retenido", "Retenido", "retenido", 16), ("liquido", "Líquido Pagado", "money", 16),
                        ("nro_cheque", "Nº Cheque (R8)", "text", 12), ("ck_estado", "Estado Cheque", "text", 13), ("ck_fecha_entregado", "Fecha Entregado", "date", 12),
                        ("ck_fecha_conciliacion", "Fecha Conciliación", "date", 12)],
                       sumas=("total_autorizado", "retenido", "liquido"), nota="Retenido = Total Aprobado − Líquido Pagado (fórmula). Subtotales con SUBTOTAL(9): se recalculan al filtrar. No incluye pagos anulados.")

    # --- Preventivos y compromisos por apertura programática (R9), con subtotales por categoría programática
    if len(ind.prev_comp):
        pc = ind.prev_comp.copy()
        pc["cat_txt"] = pc["cat_prg"] + "  " + pc["desc_cat_prg"].fillna("").astype(str).str.strip()
        _hoja_agrupada(wb, fm, "Prev y Compromisos", f"Preventivos y compromisos por apertura programática (Reporte 9) · al {fecha_larga(ind.fecha_corte)}", pc, "cat_txt",
                       [("cat_prg", "Cat. Programática", "text", 14), ("desc_cat_prg", "Descripción Cat. Programática", "text", 44), ("fecha_registro", "Fecha de Registro", "date", 12),
                        ("clave_c31", "Nº C-31", "text", 16), ("glosa", "Glosa", "text", 60), ("preventivo", "Monto Preventivo", "money", 16), ("comprometido", "Monto Comprometido", "money", 16),
                        ("devengado", "Devengado", "money", 15), ("pagado", "Pagado", "money", 15), ("saldo_comprometer", "Saldo por Comprometer", "saldo_comprometer", 16),
                        ("saldo_devengar", "Saldo por Devengar", "saldo_devengar", 16), ("saldo_pagar", "Saldo por Pagar", "saldo_pagar", 16), ("situacion", "Situación", "text", 30)],
                       sumas=("preventivo", "comprometido", "devengado", "pagado", "saldo_comprometer", "saldo_devengar", "saldo_pagar"),
                       nota="Saldo por Comprometer = Preventivo − Comprometido · Saldo por Devengar = (Comprometido, o el Preventivo si aún no se comprometió) − Devengado · "
                            "Saldo por Pagar = Devengado − Pagado (fórmulas vivas). No incluye documentos ELABORADO/VERIFICADO.")

    # --- Pagos por libreta
    if len(ind.por_libreta):
        ws = wb.add_worksheet("Pagos por Libreta")
        ws.write_string(0, 0, f"Pagos (Reporte 9) por libreta bancaria · al {fecha_larga(ind.fecha_corte)}", fm["titulo"])
        cols = [("libreta", "Nº Libreta", 16), ("denominacion", "Denominación", 48), ("cuenta", "Cuenta", 18), ("banco", "Banco", 8),
                ("documentos", "N° de pagos", 11), ("pagado", "Total pagado (Bs)", 18)]
        for j, (f, h_, w) in enumerate(cols):
            ws.write_string(2, j, h_, fm["head"]); ws.set_column(j, j, w)
        for i, rec in enumerate(ind.por_libreta.to_dict("records"), start=3):
            for j, (f, _, _) in enumerate(cols):
                v = rec.get(f)
                if f == "pagado":
                    ws.write_number(i, j, float(v), fm["money"])
                elif f == "documentos":
                    ws.write_number(i, j, int(v), fm["int"])
                else:
                    ws.write_string(i, j, "" if v is None or (isinstance(v, float) and np.isnan(v)) else str(v), fm["text"])
        n = len(ind.por_libreta) + 3
        ws.write_string(n, 3, "TOTAL", fm["tot_text"])
        ws.write_formula(n, 4, f"=SUM(E4:E{n})", fm["tot_money"], float(ind.por_libreta["documentos"].sum()))
        ws.write_formula(n, 5, f"=SUM(F4:F{n})", fm["tot_money"], float(ind.por_libreta["pagado"].sum()))
        ws.autofilter(2, 0, n - 1, len(cols) - 1); ws.freeze_panes(3, 0)

    # --- Pendientes de pago
    if len(ind.pendientes):
        p = ind.pendientes.copy()
        ws = wb.add_worksheet("Devengados pendientes")
        ws.write_string(0, 0, f"Devengados con saldo pendiente de pago · al {fecha_larga(ind.fecha_corte)}", fm["titulo"])
        cols = [("clave_base", "Prev.Com.Dev.", 14), ("nro_doc", "Hoja de Ruta", 11), ("cat_prg", "Cat. Prog.", 12), ("fte", "Fte.", 6), ("org", "Org.", 6),
                ("objeto", "Partida", 9), ("devengado", "Devengado", 15), ("pagado", "Pagado", 15), ("saldo_pendiente", "Saldo Pendiente", 15), ("resumen", "Glosa", 90)]
        for j, (f, h_, w) in enumerate(cols):
            ws.write_string(2, j, h_, fm["head"]); ws.set_column(j, j, w)
        for i, rec in enumerate(p.to_dict("records"), start=3):
            for j, (f, _, _) in enumerate(cols):
                v = rec.get(f)
                if f in ("devengado", "pagado"):
                    ws.write_number(i, j, float(v), fm["money"])
                elif f == "saldo_pendiente":
                    ws.write_formula(i, j, f"=G{i + 1}-H{i + 1}", fm["money"], float(v))
                else:
                    ws.write_string(i, j, "" if v is None else str(v), fm["text"])
        n = len(p) + 3
        ws.write_string(n, 5, "TOTAL", fm["tot_text"])
        for j, L in ((6, "G"), (7, "H"), (8, "I")):
            ws.write_formula(n, j, f"=SUM({L}4:{L}{n})", fm["tot_money"], float(p[["devengado", "pagado", "saldo_pendiente"][j - 6]].sum()))
        ws.autofilter(2, 0, n - 1, len(cols) - 1); ws.freeze_panes(3, 0)

    # --- SIP
    sd = ind.sip.get("detalle")
    if sd is not None and len(sd):
        ws = wb.add_worksheet("Gastos SIP")
        ws.write_string(0, 0, f"Pagos sin imputación presupuestaria (SIP) según Reporte 10 · al {fecha_larga(ind.fecha_corte)}", fm["titulo"])
        cols = [("nro_cbte_norm", "Nro. Cbte.", 15), ("nro_pago", "Nro. Pago", 12), ("beneficiario", "Beneficiario", 36), ("documento", "CI/NIT", 13),
                ("fecha_gen_pago", "Fecha Pago", 12), ("estado", "Estado", 14), ("total_autorizado", "Total Autorizado", 15), ("total_liquido", "Total Líquido", 15),
                ("glosa", "Glosa", 90)]
        for j, (f, h_, w) in enumerate(cols):
            ws.write_string(2, j, h_, fm["head"]); ws.set_column(j, j, w)
        for i, rec in enumerate(sd.to_dict("records"), start=3):
            for j, (f, _, _) in enumerate(cols):
                v = rec.get(f)
                if f.startswith("total"):
                    ws.write_number(i, j, float(v or 0), fm["money"])
                elif f == "fecha_gen_pago" and pd.notna(v):
                    ws.write_datetime(i, j, pd.Timestamp(v).to_pydatetime(), fm["date"])
                else:
                    ws.write_string(i, j, "" if v is None or (isinstance(v, float) and np.isnan(v)) else str(v), fm["text"])
        n = len(sd) + 3
        ws.write_string(n, 5, "TOTAL", fm["tot_text"])
        ws.write_formula(n, 6, f"=SUM(G4:G{n})", fm["tot_money"], float(sd["total_autorizado"].sum()))
        ws.write_formula(n, 7, f"=SUM(H4:H{n})", fm["tot_money"], float(sd["total_liquido"].sum()))
        ws.autofilter(2, 0, n - 1, len(cols) - 1); ws.freeze_panes(3, 0)
    wb.close()
    return path


def write_auditoria(path: str | Path, checks: list[dict], extra: dict[str, pd.DataFrame] | None = None) -> Path:
    wb = xlsxwriter.Workbook(str(path))
    fm = _formats(wb)
    ok_f = wb.add_format({"bg_color": "#C6EFCE", "font_color": "#006100", "bold": True})
    bad_f = wb.add_format({"bg_color": "#FFC7CE", "font_color": "#9C0006", "bold": True})
    ws = wb.add_worksheet("Controles")
    for j, h in enumerate(["Control", "Valor en PDF de control", "Valor obtenido del Excel", "Resultado", "Detalle"]):
        ws.write_string(0, j, h, fm["head"])
    ws.set_column(0, 0, 38); ws.set_column(1, 2, 24); ws.set_column(3, 3, 12); ws.set_column(4, 4, 60)
    for i, c in enumerate(checks, start=1):
        ws.write_string(i, 0, str(c["control"]))
        for j, k in ((1, "pdf"), (2, "excel")):
            v = c[k]
            (ws.write_number if isinstance(v, (int, float)) else ws.write_string)(i, j, v if isinstance(v, (int, float)) else str(v), fm["money"] if isinstance(v, float) else fm["text"])
        ws.write_string(i, 3, "COINCIDE" if c["ok"] else "DIFERENCIA", ok_f if c["ok"] else bad_f)
        ws.write_string(i, 4, c.get("detalle", ""))
    for name, df in (extra or {}).items():
        if df is None or df.empty:
            continue
        w2 = wb.add_worksheet(name[:31])
        for j, col in enumerate(df.columns):
            w2.write_string(0, j, str(col), fm["head"]); w2.set_column(j, j, 20)
        for i, row in enumerate(df.itertuples(index=False), start=1):
            for j, v in enumerate(row):
                if isinstance(v, (int, float, np.floating)) and not pd.isna(v):
                    w2.write_number(i, j, float(v), fm["money"])
                else:
                    w2.write_string(i, j, "" if pd.isna(v) else str(v))
    wb.close()
    return Path(path)
