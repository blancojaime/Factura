"""Contenido del Informe Ejecutivo como lista de bloques neutrales (se renderiza a Word y a PDF)."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from app.reports import analisis, narrativa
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


def _s(v, n: int | None = None) -> str:
    """Texto limpio: None/NaN -> '' (evita 'nan' en las tablas)."""
    if v is None or (isinstance(v, float) and pd.isna(v)) or v is pd.NaT:
        return ""
    t = str(v)
    return t[:n] if n else t


def _analisis(B: list, a: dict):
    """Bloque 'Interpretación · Conclusión · Recomendaciones' (se renderiza sombreado en Word y PDF)."""
    if a:
        B.append(("analisis", a))


def _fte_org_txt(r) -> str:
    f = f"{r['fte']}" + (f" {r['desc_fte']}" if str(r.get("desc_fte", "")).strip() else "")
    o = f"{r['org']}" + (f" {r['desc_org']}" if str(r.get("desc_org", "")).strip() else "")
    return f"{f} / {o}"


def construir(ind: Indicadores, entidad: dict, imgs: dict[str, Path], auditoria: dict | None = None,
              explic: dict | None = None, ej_stats: dict | None = None, detalle_max: int | None = 400) -> tuple[dict, list]:
    """Informe de lo GENERAL a lo ESPECÍFICO: programa → categoría programática → categoría × fuente/organismo → partidas → detalle por C-31.
    detalle_max=None incluye TODAS las líneas del detalle en el documento (puede tener cientos de páginas); por defecto las 400 de mayor importe."""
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

    # 1 resumen -----------------------------------------------------------------------------------------------------------------
    B.append(("h1", nxt("Resumen ejecutivo")))
    for par in narrativa.resumen_ejecutivo(ind, entidad):
        B.append(("p", par))
    kp = [["Presupuesto Vigente", fmt_bo(t["pres_vigente"]), "100,00%"], ["Devengado", fmt_bo(t["devengado"]), fmt_pct(t["pct_dev"])],
          ["Pagado", fmt_bo(t["pagado"]), fmt_pct(t["pct_pag_vig"])], ["Saldo por Devengar", fmt_bo(t["saldo_devengar"]), fmt_pct(100 - t["pct_dev"])]]
    B.append(_tab(["Indicador clave", "Importe (Bs)", "% del Vigente"], kp, [3, 1.6, 1.2], [L, R, R], font=8.5))
    B.append(("note", f"Indicadores de eficiencia: Devengado/Vigente {fmt_pct(t['pct_dev'])} · Pagado/Devengado {fmt_pct(t['pct_pag_dev'])} · "
                      f"Ritmo lineal esperado a la fecha de corte: {fmt_pct(ind.ritmo)}."))
    B.append(("note", "Estructura del informe: de lo general a lo específico (programa → categoría programática → categoría por fuente y organismo → partidas → detalle por C-31). "
                      "Cada cuadro incluye su interpretación, conclusión y recomendaciones de estrategia de ejecución."))

    # 2 global ------------------------------------------------------------------------------------------------------------------
    B.append(("h1", nxt("Ejecución presupuestaria global")))
    glob_rows = [
        ["Presupuesto Inicial", fmt_bo(t["pres_inicial"]), fmt_pct(100 * t["pres_inicial"] / t["pres_vigente"] if t["pres_vigente"] else 0)],
        ["(+/−) Modificaciones aprobadas", fmt_bo(t["mod_aprobadas"]), fmt_pct(100 * t["mod_aprobadas"] / t["pres_vigente"] if t["pres_vigente"] else 0)],
        ["Presupuesto Vigente", fmt_bo(t["pres_vigente"]), "100,00%"], ["Preventivo", fmt_bo(t["preventivo"]), fmt_pct(t["pct_prev"])], ["Compromiso", fmt_bo(t["compromiso"]), fmt_pct(t["pct_comp"])],
        ["Devengado", fmt_bo(t["devengado"]), fmt_pct(t["pct_dev"])], ["Pagado", fmt_bo(t["pagado"]), fmt_pct(t["pct_pag_vig"])],
        ["Saldo por Devengar", fmt_bo(t["saldo_devengar"]), fmt_pct(100 - t["pct_dev"])],
        ["Saldo Devengado por Pagar", fmt_bo(t["saldo_por_pagar"]), fmt_pct(100 * t["saldo_por_pagar"] / t["pres_vigente"] if t["pres_vigente"] else 0)]]
    B.append(_tab(["Concepto", "Importe (Bs)", "% s/ Vigente"], glob_rows, [3, 1.6, 1.2], [L, R, R], font=8.5))
    from app.reports.indicadores import fecha_larga as _fl
    brecha = t["preventivo"] - t["devengado"]
    _analisis(B, {
        "interpretacion": f"Del presupuesto vigente ({fmt_bo(t['pres_vigente'])}) se ha preventivado el {fmt_pct(t['pct_prev'], 1)}, comprometido el {fmt_pct(t['pct_comp'], 1)}, devengado el {fmt_pct(t['pct_dev'], 1)} y pagado el {fmt_pct(t['pct_pag_vig'], 1)}. "
                          f"Al {_fl(ind.fecha_corte)} ha transcurrido el {fmt_pct(ind.ritmo, 1)} del año (ritmo lineal esperado). Entre el preventivo y el devengado hay una brecha de Bs {fmt_bo(brecha)} aún por ejecutar, y el pagado equivale al {fmt_pct(t['pct_pag_dev'], 1)} de lo devengado.",
        "conclusion": f"La ejecución devengada de {fmt_pct(t['pct_dev'], 1)} está " + ("por encima de" if t["pct_dev"] > ind.ritmo + 5 else "en línea con" if t["pct_dev"] >= ind.ritmo - 5 else "por debajo de") +
                      f" el ritmo esperado; el cierre del ciclo de pago ({fmt_pct(t['pct_pag_dev'], 1)}) " + ("es sólido." if t["pct_pag_dev"] >= 90 else "requiere atención."),
        "recomendacion": ["Fijar una meta mensual de devengado para acercar la ejecución al ritmo lineal y evitar la concentración de gasto al cierre de la gestión.",
                          "Acelerar la conversión de preventivos y compromisos en devengado (recepciones, conformidades, informes de pago).",
                          "Mantener el pago de lo devengado en plazos cortos y cuidar la disponibilidad de caja por fuente."]})
    if "cat" in imgs:
        B.append(("img", imgs["cat"], 17.0, "Gráfico 1. Presupuesto Vigente, Devengado y Pagado por categoría programática."))

    # 3 programa (a) ------------------------------------------------------------------------------------------------------------
    if len(ind.por_programa):
        B.append(("h1", nxt("Ejecución presupuestaria por Programa")))
        B.append(_tabla_exec(ind.por_programa, [("programa", "PRG"), ("desc_programa", "Denominación del Programa")], [0.7, 3.0]))
        _analisis(B, analisis.programa(ind))

    # 4 categoría programática (b) ----------------------------------------------------------------------------------------------
    B.append(("h1", nxt("Ejecución presupuestaria por Categoría Programática")))
    B.append(("p", f"La categoría programática se compone de PRG (programa), PRY (proyecto) y ACT (actividad). Se muestran las {min(25, len(ind.por_cat))} de mayor presupuesto vigente de {len(ind.por_cat)}; "
                   "el detalle completo está en el anexo Excel."))
    B.append(_tabla_exec(ind.por_cat, [("cat_prg", "PRG.PRY.ACT"), ("desc_cat_prg", "Apertura programática")], [1.7, 2.35], limit=25))
    _analisis(B, analisis.categoria(ind))

    # 5 categoría × fuente × organismo (c) --------------------------------------------------------------------------------------
    B.append(("h1", nxt("Ejecución presupuestaria por Categoría Programática, Fuente y Organismo Financiador")))
    B.append(("h2", "Resumen por Fuente y Organismo"))
    B.append(_tabla_exec(ind.por_fuente_org, [("fte", "Fte."), ("org", "Org."), ("nombre", "Descripción")], [0.55, 0.55, 2.0]))
    if "fuente" in imgs:
        B.append(("img", imgs["fuente"], 14.0, "Gráfico 2. Distribución del gasto devengado por fuente de financiamiento."))
    B.append(("h2", "Detalle por Categoría Programática, Fuente y Organismo"))
    cfo = ind.cat_fte_org.sort_values("pres_vigente", ascending=False).copy()
    cfo["fo"] = cfo.apply(lambda r: f"{r['fte']}/{r['org']}", axis=1)
    lim = None if detalle_max is None else 40
    B.append(("p", f"Se presentan {'todas las filas' if lim is None or len(cfo) <= (lim or 0) else 'las ' + str(lim) + ' de mayor presupuesto'} ({len(cfo)} combinaciones en total; el listado completo está en el anexo Excel)."))
    B.append(_tabla_exec(cfo, [("cat_prg", "PRG.PRY.ACT"), ("fo", "Fte/Org"), ("desc_cat_prg", "Apertura programática")], [1.45, 0.65, 1.95], limit=lim))
    _analisis(B, analisis.cat_fuente_org(ind))

    # 6 partidas (d) ------------------------------------------------------------------------------------------------------------
    B.append(("h1", nxt("Ejecución presupuestaria por Partidas")))
    limp = None if detalle_max is None else 30
    B.append(("p", f"Clasificador por objeto del gasto: {len(ind.por_partida)} partidas; se muestran {'todas' if limp is None else 'las ' + str(min(limp, len(ind.por_partida))) + ' de mayor presupuesto'}."))
    B.append(_tabla_exec(ind.por_partida, [("objeto", "Partida"), ("desc_objeto", "Descripción")], [0.8, 3.2], limit=limp))
    _analisis(B, analisis.partidas(ind))

    # 7 detalle (e) -------------------------------------------------------------------------------------------------------------
    if len(ind.detalle):
        B.append(("h1", nxt("Ejecución presupuestaria detallada por comprobante C-31")))
        d = ind.detalle
        total_filas = len(d)
        if detalle_max is not None and total_filas > detalle_max:
            idx = (d["imp_pago"].fillna(0).abs() + d["imp_devengado"].fillna(0).abs()).sort_values(ascending=False).head(detalle_max).index
            d = d.loc[sorted(idx)]
            B.append(("p", f"El detalle completo tiene {total_filas} líneas. Por razones de extensión se muestran las {detalle_max} de mayor importe, ordenadas por programa y categoría; "
                           "el listado íntegro está en el anexo Excel (hoja «Detalle C-31») y en la Tabla Plana Integral."))
        B.append(("note", "Columnas: programa (PRG), categoría programática, comprobante C-31 (Nº Prev.Com.Dev.Pag.Sec.SIP), fecha, partida, fuente, organismo, glosa, beneficiario, "
                          "Nº de cheque (pagos sin registro de transferencia), Nº de transferencia SIGEP y montos devengado y pagado."))
        _analisis(B, analisis.detalle(ind))
        B.append(("orient", "landscape"))
        rows = []
        for r in d.itertuples(index=False):
            rr = r._asdict()
            f = rr.get("fecha")
            rows.append([_s(rr.get("prg")), _s(rr.get("cat_prg")), _s(rr.get("clave_c31")), f.strftime("%d/%m/%Y") if pd.notna(f) else "", _s(rr.get("objeto")),
                         _s(rr.get("fte")), _s(rr.get("org")), _s(rr.get("glosa"), 95), _s(rr.get("tes_beneficiario"), 34),
                         _s(rr.get("nro_cheque")), _s(rr.get("nro_transferencia")), fmt_bo(rr.get("imp_devengado") or 0), fmt_bo(rr.get("imp_pago") or 0)])
        rows.append(["", "", "", "", "", "", "", "TOTAL " + ("(líneas mostradas)" if len(d) < total_filas else ""), "", "", "", fmt_bo(d["imp_devengado"].fillna(0).sum()), fmt_bo(d["imp_pago"].fillna(0).sum())])
        B.append(_tab(["PRG", "Cat. Prog.", "C-31", "Fecha", "Partida", "Fte", "Org", "Glosa", "Beneficiario", "Cheque", "Transf.", "Devengado", "Pagado"], rows,
                      [0.5, 1.45, 1.3, 0.85, 0.8, 0.4, 0.45, 3.9, 2.0, 0.85, 0.9, 1.05, 1.05], [L, L, L, L, L, L, L, L, L, L, L, R, R], total=True, font=6))
        B.append(("orient", "portrait"))

    # 8 análisis complementario -------------------------------------------------------------------------------------------------
    B.append(("h1", nxt("Análisis complementario")))
    B.append(("h2", "Ejecución por Grupo de Gasto"))
    g = ind.por_grupo.copy()
    g["grupo_txt"] = g["grupo_gasto"].map(lambda x: f"{x}000")
    B.append(_tabla_exec(g, [("grupo_txt", "Grupo"), ("nombre", "Descripción")], [0.7, 2.7]))
    if "grupo" in imgs:
        B.append(("img", imgs["grupo"], 15.5, "Gráfico 3. Ejecución por grupo de gasto."))
    _analisis(B, analisis.grupo(ind))
    if len(ind.por_libreta):
        B.append(("h2", "Pagos por libreta bancaria"))
        pl = ind.por_libreta.head(25)
        rows = [[str(r.libreta), str(r.denominacion), str(r.documentos), fmt_bo(r.pagado)] for r in pl.itertuples()]
        rows.append(["", "TOTAL" + (f" ({len(ind.por_libreta)} libretas)" if len(ind.por_libreta) > 25 else ""), str(int(ind.por_libreta["documentos"].sum())), fmt_bo(ind.por_libreta["pagado"].sum())])
        B.append(_tab(["Nº Libreta", "Denominación", "N° pagos", "Total pagado (Bs)"], rows, [1.6, 3.6, 0.8, 1.7], [L, L, R, R], total=True, font=8))
        _analisis(B, analisis.libretas(ind))
    sipd = ind.sip
    B.append(("h2", "Gastos Sin Imputación Presupuestaria (SIP)"))
    if sipd["registros"] or sipd["anulados"]:
        if len(sipd["por_estado"]):
            B.append(_tab(["Estado en Tesorería", "N° de pagos", "Líquido pagable (Bs)"], [[r.estado, str(r.registros), fmt_bo(r.monto)] for r in sipd["por_estado"].itertuples()], [2.4, 1.2, 1.8], [L, R, R], font=8.5))
        if len(sipd["top"]):
            B.append(_tab(["Beneficiario", "N° de pagos", "Líquido pagable (Bs)"], [[str(r.beneficiario), str(r.registros), fmt_bo(r.monto)] for r in sipd["top"].itertuples()], [3, 1.1, 1.8], [L, R, R], font=8))
        _analisis(B, analisis.sip(ind))
    else:
        B.append(("p", "No se identificaron pagos SIP en el Reporte 10."))
    B.append(("h2", "Saldos por ejecutar y devengados pendientes de pago"))
    topc = ind.por_cat.sort_values("saldo_devengar", ascending=False).head(10)
    B.append(_tab(["PRG.PRY.ACT", "Apertura programática", "P. Vigente", "Devengado", "Saldo x Devengar", "% Dev."],
                  [[r.cat_prg, r.desc_cat_prg.strip(), fmt_bo(r.pres_vigente), fmt_bo(r.devengado), fmt_bo(r.saldo_devengar), fmt_pct(r.pct_dev, 1)] for r in topc.itertuples()],
                  [1.7, 2.6, 1.3, 1.3, 1.4, 0.7], [L, L, R, R, R, R]))
    if len(ind.pendientes):
        pp = ind.pendientes.head(10)
        B.append(("p", f"Devengados (agrupados por Nº Prev.-Com.-Dev.) con saldo por pagar: {len(ind.pendientes)} por Bs {fmt_bo(ind.pendientes['saldo_pendiente'].sum())}."))
        B.append(_tab(["Prev.Com.Dev.", "Hoja de ruta", "Cat. Prog.", "Partida", "Devengado", "Pagado", "Saldo pendiente"],
                      [[r.clave_base, _s(r.nro_doc), r.cat_prg, _s(r.objeto), fmt_bo(r.devengado), fmt_bo(r.pagado), fmt_bo(r.saldo_pendiente)] for r in pp.itertuples()],
                      [1.0, 0.9, 1.4, 0.7, 1.2, 1.2, 1.3], [L, L, L, L, R, R, R], font=7.5))
        _analisis(B, analisis.pendientes(ind))
    if c:
        B.append(("h2", "Conciliación Presupuesto – Tesorería (Reporte 9 vs. Reporte 10)"))
        rows = [["Documentos de pago en Reporte 9", str(c["r9_docs_pago"]), ""], ["…conciliados con el Reporte 10", str(c["r9_docs_pago_con_r10"]), fmt_pct(c["pct_conciliacion_cantidad"])],
                ["…sin registro en el Reporte 10 (Bs " + fmt_bo(c["monto_pago_sin_r10"]) + ")", str(c["r9_docs_pago_sin_r10"]), fmt_pct(100 - c["pct_conciliacion_cantidad"])],
                ["Conciliación en importe", "", fmt_pct(c["pct_conciliacion_monto"])], ["Registros del Reporte 10 (Tesorería)", str(c["r10_registros"]), ""],
                ["…cruzados por clave C-31", str(c["r10_cruce_por_c31"]), ""], ["…cruzados por Nro. de Pago", str(c["r10_cruce_por_nro_pago"]), ""],
                ["…sin cruce: SIP", str(c["r10_sin_cruce_sip"]), ""], ["…sin cruce: pagos anulados", str(c["r10_sin_cruce_anulado"]), ""], ["…sin cruce: otros", str(c["r10_sin_cruce_otros"]), ""],
                ["Cruces con diferencia de importe", str(c["dif_monto_cruces"]), ""]]
        B.append(_tab(["Concepto", "Cantidad", "%"], rows, [4.2, 1.0, 1.0], [L, R, R], font=8.5))
        _analisis(B, analisis.conciliacion(ind))

    # 9 verificación ------------------------------------------------------------------------------------------------------------
    B.append(("h1", nxt("Verificación de integridad de la información")))
    chk = []
    if ej_stats:
        chk.append(["Reporte 1 vs. Reporte 7 (categorías con diferencia)", str(ej_stats.get("categorias_con_diferencia_r1_r7", "—")), "OK" if ej_stats.get("categorias_con_diferencia_r1_r7", 1) == 0 else "REVISAR"])
        chk.append(["Registros del Reporte 1 sin descripción programática", str(ej_stats.get("filas_sin_descripcion", "—")), "OK" if ej_stats.get("filas_sin_descripcion", 1) == 0 else "REVISAR"])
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

    # 10 conclusiones y estrategia ----------------------------------------------------------------------------------------------
    B.append(("h1", nxt("Conclusiones generales y estrategia de ejecución")))
    B.append(("bullets", narrativa.conclusiones(ind)))
    B.append(("h2", "Estrategia recomendada para el resto de la gestión"))
    B.append(("bullets", [
        "Meta mensual de devengado por programa, con responsable y cronograma de contrataciones para las categorías de mayor saldo (sección de categorías programáticas).",
        "Seguimiento semanal de la cadena preventivo → compromiso → devengado → pago, empezando por los comprobantes antiguos.",
        "Coordinación mensual con Tesorería por fuente y organismo para asegurar disponibilidad antes de comprometer.",
        "Reprogramación oportuna (modificaciones presupuestarias conforme a la normativa) de los saldos de categorías sin ejecución prevista.",
        "Conciliación mensual Reporte 9 – Reporte 10 y regularización inmediata de pagos sin imputación o sin respaldo de Tesorería."]))
    B.append(("firmas", [(entidad.get("resp_presupuesto", ""), "Responsable de Presupuestos"), (entidad.get("resp_tesoreria", ""), "Responsable de Tesorería"),
                         (entidad.get("mae", ""), entidad.get("cargo_mae") or "Máxima Autoridad Ejecutiva")]))
    return portada, B
