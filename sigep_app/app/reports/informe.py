"""Contenido del Informe Ejecutivo como lista de bloques neutrales (se renderiza a Word y a PDF)."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from app.reports import narrativa
from app.reports.indicadores import Indicadores, fecha_larga
from app.utils.numfmt import fmt_bo, fmt_pct

R, L = "r", "l"


def _tab(header, rows, widths, align, total=False, font=7.5):
    return ("table", dict(header=header, rows=rows, widths=widths, align=align, total=total, font=font))


def _tabla_exec(df: pd.DataFrame, key_cols: list[tuple[str, str]], widths_key: list[float], total_label="TOTAL", limit: int | None = None):
    """Tabla estándar de ejecución con totales. key_cols: [(campo, encabezado)] de las columnas descriptivas."""
    d = df.copy()
    otras = None
    if limit and len(d) > limit:
        otras = d.iloc[limit:]
        d = d.iloc[:limit]
    head = [h for _, h in key_cols] + ["P. Vigente", "Devengado", "Pagado", "% Dev.", "% Pag/Dev", "Saldo x Devengar"]
    rows = []
    for r in d.itertuples(index=False):
        rec = r._asdict() if hasattr(r, "_asdict") else dict(zip(d.columns, r))
        rows.append([str(rec[k]).strip() for k, _ in key_cols] + [fmt_bo(rec["pres_vigente"]), fmt_bo(rec["devengado"]), fmt_bo(rec["pagado"]),
                                                                  fmt_pct(rec["pct_dev"], 1), fmt_pct(rec["pct_pag_dev"], 1), fmt_bo(rec["saldo_devengar"])])
    if otras is not None and len(otras):
        v, dv, pg = otras["pres_vigente"].sum(), otras["devengado"].sum(), otras["pagado"].sum()
        rows.append([""] * (len(key_cols) - 1) + [f"Otras {len(otras)} categorías / registros"] + [fmt_bo(v), fmt_bo(dv), fmt_bo(pg),
                    fmt_pct(100 * dv / v if v else 0, 1), fmt_pct(100 * pg / dv if dv else 0, 1), fmt_bo(v - dv)])
    V, D, P = df["pres_vigente"].sum(), df["devengado"].sum(), df["pagado"].sum()
    rows.append([""] * (len(key_cols) - 1) + [total_label] + [fmt_bo(V), fmt_bo(D), fmt_bo(P), fmt_pct(100 * D / V if V else 0, 1),
                                                           fmt_pct(100 * P / D if D else 0, 1), fmt_bo(V - D)])
    align = [L] * len(key_cols) + [R] * 6
    return _tab(head, rows, widths_key + [1.25, 1.25, 1.25, 0.7, 0.8, 1.25], align, total=True)


def construir(ind: Indicadores, entidad: dict, imgs: dict[str, Path], auditoria: dict | None = None,
              explic: dict | None = None, ej_stats: dict | None = None) -> tuple[dict, list]:
    t, c = ind.totales, ind.conciliacion
    portada = dict(
        entidad=entidad.get("nombre") or "ENTIDAD PÚBLICA", codigo=entidad.get("codigo_sigep", ""), logo=entidad.get("logo_path"),
        titulo="INFORME DE EJECUCIÓN PRESUPUESTARIA Y FINANCIERA", subtitulo=f"Gestión {ind.gestion} · al {fecha_larga(ind.fecha_corte)}",
        ciudad=entidad.get("ciudad", ""), fecha=fecha_larga(pd.Timestamp.today()),
        mae=entidad.get("mae", ""), cargo_mae=entidad.get("cargo_mae", ""),
        resp_pres=entidad.get("resp_presupuesto", ""), resp_tes=entidad.get("resp_tesoreria", ""))
    B: list = []
    _n = [0]

    def nxt(titulo: str) -> str:
        _n[0] += 1
        return f"{_n[0]}. {titulo}"
    # 1 -----------------------------------------------------------------------------------------------------------------------
    B.append(("h1", nxt("Resumen ejecutivo")))
    for par in narrativa.resumen_ejecutivo(ind, entidad):
        B.append(("p", par))
    kp = [["Presupuesto Vigente", fmt_bo(t["pres_vigente"]), "100,00%"],
          ["Devengado", fmt_bo(t["devengado"]), fmt_pct(t["pct_dev"])],
          ["Pagado", fmt_bo(t["pagado"]), fmt_pct(t["pct_pag_vig"])],
          ["Saldo por Devengar", fmt_bo(t["saldo_devengar"]), fmt_pct(100 - t["pct_dev"])]]
    B.append(_tab(["Indicador clave", "Importe (Bs)", "% del Vigente"], kp, [3, 1.6, 1.2], [L, R, R], font=8.5))
    B.append(("note", f"Indicadores de eficiencia: Devengado/Vigente {fmt_pct(t['pct_dev'])} · Pagado/Devengado {fmt_pct(t['pct_pag_dev'])}."))
    # 2 -----------------------------------------------------------------------------------------------------------------------
    B.append(("h1", nxt("Ejecución presupuestaria de gastos")))
    glob_rows = [
        ["Presupuesto Inicial", fmt_bo(t["pres_inicial"]), fmt_pct(100 * t["pres_inicial"] / t["pres_vigente"] if t["pres_vigente"] else 0)],
        ["(+/−) Modificaciones aprobadas", fmt_bo(t["mod_aprobadas"]), fmt_pct(100 * t["mod_aprobadas"] / t["pres_vigente"] if t["pres_vigente"] else 0)],
        ["Presupuesto Vigente", fmt_bo(t["pres_vigente"]), "100,00%"],
        ["Preventivo", fmt_bo(t["preventivo"]), fmt_pct(t["pct_prev"])], ["Compromiso", fmt_bo(t["compromiso"]), fmt_pct(t["pct_comp"])],
        ["Devengado", fmt_bo(t["devengado"]), fmt_pct(t["pct_dev"])], ["Pagado", fmt_bo(t["pagado"]), fmt_pct(t["pct_pag_vig"])],
        ["Saldo por Devengar", fmt_bo(t["saldo_devengar"]), fmt_pct(100 - t["pct_dev"])],
        ["Saldo Devengado por Pagar", fmt_bo(t["saldo_por_pagar"]), fmt_pct(100 * t["saldo_por_pagar"] / t["pres_vigente"] if t["pres_vigente"] else 0)]]
    B.append(_tab(["Concepto", "Importe (Bs)", "% s/ Vigente"], glob_rows, [3, 1.6, 1.2], [L, R, R], font=8.5))
    if "cat" in imgs:
        B.append(("img", imgs["cat"], 17.0, "Gráfico 1. Presupuesto Vigente, Devengado y Pagado por categoría programática."))
    # 3a programa -------------------------------------------------------------------------------------------------------------
    if len(ind.por_programa):
        B.append(("h1", nxt("Ejecución por Programa Presupuestario")))
        B.append(_tabla_exec(ind.por_programa, [("programa", "Programa"), ("desc_programa", "Denominación")], [0.8, 2.9]))
    # 3 -----------------------------------------------------------------------------------------------------------------------
    B.append(("h1", nxt("Ejecución por Categoría Programática")))
    B.append(("p", f"Se detallan las {min(20, len(ind.por_cat))} categorías de mayor presupuesto vigente, de un total de {len(ind.por_cat)}. "
                   "El detalle completo por estructura programática y partida se encuentra en el anexo Excel."))
    B.append(_tabla_exec(ind.por_cat, [("cat_prg", "Cat. Prog."), ("desc_cat_prg", "Descripción")], [1.55, 2.4], limit=20))
    # 4 -----------------------------------------------------------------------------------------------------------------------
    B.append(("h1", nxt("Ejecución por Fuente de Financiamiento")))
    B.append(_tabla_exec(ind.por_fuente_org, [("fte", "Fte."), ("org", "Org."), ("nombre", "Descripción")], [0.55, 0.55, 2.0]))
    if "fuente" in imgs:
        B.append(("img", imgs["fuente"], 15.0, "Gráfico 2. Distribución del gasto devengado por fuente de financiamiento."))
    # 4b libretas -------------------------------------------------------------------------------------------------------------
    if len(ind.por_libreta):
        B.append(("h1", nxt("Pagos por libreta bancaria")))
        B.append(("p", "Pagos registrados en el Reporte 9, agrupados por la libreta de la que se pagó. La denominación proviene de las libretas importadas en Configuración."))
        pl = ind.por_libreta.head(25)
        rows = [[str(r.libreta), str(r.denominacion), str(r.documentos), fmt_bo(r.pagado)] for r in pl.itertuples()]
        rows.append(["", "TOTAL" + (f" ({len(ind.por_libreta)} libretas)" if len(ind.por_libreta) > 25 else ""), str(int(ind.por_libreta["documentos"].sum())), fmt_bo(ind.por_libreta["pagado"].sum())])
        B.append(_tab(["Nº Libreta", "Denominación", "N° pagos", "Total pagado (Bs)"], rows, [1.6, 3.6, 0.8, 1.7], [L, L, R, R], total=True, font=8))
    # 5 -----------------------------------------------------------------------------------------------------------------------
    B.append(("h1", nxt("Ejecución por Grupo de Gasto")))
    g = ind.por_grupo.copy()
    g["grupo_txt"] = g["grupo_gasto"].map(lambda x: f"{x}0000")
    B.append(_tabla_exec(g, [("grupo_txt", "Grupo"), ("nombre", "Descripción")], [0.7, 2.7]))
    if "grupo" in imgs:
        B.append(("img", imgs["grupo"], 16.5, "Gráfico 3. Ejecución por grupo de gasto."))
    # 6 SIP ------------------------------------------------------------------------------------------------------------------
    B.append(("h1", nxt("Análisis de gastos Sin Imputación Presupuestaria (SIP)")))
    sip = ind.sip
    if sip["registros"] or sip["anulados"]:
        B.append(("p", f"El Reporte 10 de Tesorería registra {sip['registros']} pagos SIP vigentes por Bs {fmt_bo(sip['monto'])} (líquido pagable), además de "
                       f"{sip['anulados']} comprobantes SIP anulados por Bs {fmt_bo(sip['monto_anulado'])}. Estos pagos no figuran en el Reporte 9 porque "
                       "no tienen preventivo ni compromiso asociado (Nº Prev. = 0 y Nº Com. = 0 en la clave C-31) y requieren regularización presupuestaria."))
        if len(sip["por_estado"]):
            B.append(_tab(["Estado en Tesorería", "N° de pagos", "Líquido pagable (Bs)"],
                          [[r.estado, str(r.registros), fmt_bo(r.monto)] for r in sip["por_estado"].itertuples()], [2.4, 1.2, 1.8], [L, R, R], font=8.5))
        if len(sip["top"]):
            B.append(("h2", "Principales beneficiarios de pagos SIP"))
            B.append(_tab(["Beneficiario", "N° de pagos", "Líquido pagable (Bs)"],
                          [[str(r.beneficiario), str(r.registros), fmt_bo(r.monto)] for r in sip["top"].itertuples()], [3, 1.1, 1.8], [L, R, R], font=8))
    else:
        B.append(("p", "No se identificaron pagos SIP en el Reporte 10."))
    # 7 saldos ----------------------------------------------------------------------------------------------------------------
    B.append(("h1", nxt("Saldos por ejecutar y devengados pendientes de pago")))
    top = ind.por_cat.sort_values("saldo_devengar", ascending=False).head(10)
    B.append(("h2", "Categorías programáticas con mayor saldo por devengar"))
    B.append(_tab(["Cat. Prog.", "Descripción", "P. Vigente", "Devengado", "Saldo x Devengar", "% Dev."],
                  [[r.cat_prg, r.desc_cat_prg.strip(), fmt_bo(r.pres_vigente), fmt_bo(r.devengado), fmt_bo(r.saldo_devengar), fmt_pct(r.pct_dev, 1)] for r in top.itertuples()],
                  [1.55, 2.4, 1.3, 1.3, 1.4, 0.7], [L, L, R, R, R, R]))
    topp = ind.por_partida.sort_values("saldo_devengar", ascending=False).head(10)
    B.append(("h2", "Partidas con mayor saldo por devengar"))
    B.append(_tab(["Partida", "Descripción", "P. Vigente", "Devengado", "Saldo x Devengar", "% Dev."],
                  [[r.objeto, str(r.desc_objeto), fmt_bo(r.pres_vigente), fmt_bo(r.devengado), fmt_bo(r.saldo_devengar), fmt_pct(r.pct_dev, 1)] for r in topp.itertuples()],
                  [0.7, 2.9, 1.3, 1.3, 1.4, 0.7], [L, L, R, R, R, R]))
    if len(ind.pendientes):
        B.append(("h2", "Devengados con saldo pendiente de pago"))
        B.append(("p", f"Se identificaron {len(ind.pendientes)} devengados (agrupados por Nº Prev.-Com.-Dev.) con saldo por pagar de Bs {fmt_bo(ind.pendientes['saldo_pendiente'].sum())}"
                       + (f", que incluyen Bs {fmt_bo(ind.explic['devengado']['no_aprobados'])} de documentos aún no aprobados (ELABORADO/VERIFICADO)."
                          if ind.explic and ind.explic['devengado']['no_aprobados'] else ".")))
        pp = ind.pendientes.head(10)
        B.append(_tab(["Prev.Com.Dev.", "Hoja de ruta", "Cat. Prog.", "Partida", "Devengado", "Pagado", "Saldo pendiente"],
                      [[r.clave_base, str(r.nro_doc), r.cat_prg, str(r.objeto), fmt_bo(r.devengado), fmt_bo(r.pagado), fmt_bo(r.saldo_pendiente)] for r in pp.itertuples()],
                      [1.0, 0.9, 1.0, 0.7, 1.2, 1.2, 1.3], [L, L, L, L, R, R, R], font=7.5))
    # 8 conciliación ----------------------------------------------------------------------------------------------------------
    if c:
        B.append(("h1", nxt("Conciliación Presupuesto – Tesorería (Reporte 9 vs. Reporte 10)")))
        B.append(("p", "El cruce se realiza por la clave única C-31 (Nº Prev.·Nº Com.·Nº Dev.·Nº Pag.·Nº Sec.·Nº SIP) del Reporte 9 contra el «Nro. Cbte.» del Reporte 10; "
                       "los comprobantes de planilla, que no traen la clave completa, se vinculan por el Nro. de Pago."))
        rows = [["Documentos de pago en Reporte 9", str(c["r9_docs_pago"]), ""],
                ["…conciliados con el Reporte 10", str(c["r9_docs_pago_con_r10"]), fmt_pct(c["pct_conciliacion_cantidad"])],
                ["…sin registro en el Reporte 10 (Bs " + fmt_bo(c["monto_pago_sin_r10"]) + ")", str(c["r9_docs_pago_sin_r10"]), fmt_pct(100 - c["pct_conciliacion_cantidad"])],
                ["Conciliación en importe", "", fmt_pct(c["pct_conciliacion_monto"])],
                ["Registros del Reporte 10 (Tesorería)", str(c["r10_registros"]), ""],
                ["…cruzados por clave C-31", str(c["r10_cruce_por_c31"]), ""], ["…cruzados por Nro. de Pago", str(c["r10_cruce_por_nro_pago"]), ""],
                ["…sin cruce: SIP (sin imputación presupuestaria)", str(c["r10_sin_cruce_sip"]), ""],
                ["…sin cruce: pagos anulados", str(c["r10_sin_cruce_anulado"]), ""],
                ["…sin cruce: otros", str(c["r10_sin_cruce_otros"]), ""],
                ["Cruces con diferencia de importe", str(c["dif_monto_cruces"]), ""]]
        B.append(_tab(["Concepto", "Cantidad", "%"], rows, [4.2, 1.0, 1.0], [L, R, R], font=8.5))
    # 9 integridad ------------------------------------------------------------------------------------------------------------
    B.append(("h1", nxt("Verificación de integridad de la información")))
    chk = []
    if ej_stats:
        chk.append(["Reporte 1 vs. Reporte 7 (categorías con diferencia)", str(ej_stats.get("categorias_con_diferencia_r1_r7", "—")),
                    "OK" if ej_stats.get("categorias_con_diferencia_r1_r7", 1) == 0 else "REVISAR"])
        chk.append(["Registros del Reporte 1 sin descripción programática", str(ej_stats.get("filas_sin_descripcion", "—")),
                    "OK" if ej_stats.get("filas_sin_descripcion", 1) == 0 else "REVISAR"])
    if auditoria:
        for a in auditoria.get("checks", []):
            chk.append([f"PDF de control · {a['control']}", f"{a['pdf'] if not isinstance(a['pdf'], float) else fmt_bo(a['pdf'])}", "OK" if a["ok"] else "DIFERENCIA"])
    if explic:
        e = explic["devengado"]
        chk.append(["Diferencia Devengado R9 − R1 (documentos no aprobados)", fmt_bo(e["dif"]), "EXPLICADA" if abs(e["sin_explicar"]) <= 0.01 else "REVISAR"])
    if chk:
        B.append(_tab(["Control", "Valor", "Resultado"], chk, [4.4, 1.3, 1.1], [L, R, "c"], font=8))
    else:
        B.append(("p", "No se cargó el PDF de control; se omiten las comparaciones externas."))
    # 10 conclusiones ----------------------------------------------------------------------------------------------------------
    B.append(("h1", nxt("Conclusiones y observaciones")))
    B.append(("bullets", narrativa.conclusiones(ind)))
    B.append(("firmas", [(entidad.get("resp_presupuesto", ""), "Responsable de Presupuestos"), (entidad.get("resp_tesoreria", ""), "Responsable de Tesorería"),
                         (entidad.get("mae", ""), entidad.get("cargo_mae") or "Máxima Autoridad Ejecutiva")]))
    return portada, B
