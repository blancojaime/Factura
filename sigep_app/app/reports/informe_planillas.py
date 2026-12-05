"""Informe de Planillas (sueldos) · Word + PDF. Se construye con los pagos del Reporte 10 de Tipo «Planilla» (y, si se cargó, el estado de
los cheques del Reporte 8 y el devengado/pagado de servicios personales del Reporte 9).

Orden: de lo general a lo particular → resumen · panorama mensual · empleados por mes · líquido pagable por beneficiario y mes (con subtotal) ·
estado de pago · identificación de deudas · conclusión y recomendación. Cada tabla o gráfico lleva su interpretación."""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                      # noqa: E402
import numpy as np                                   # noqa: E402
import pandas as pd                                  # noqa: E402
from matplotlib.ticker import FuncFormatter          # noqa: E402

from app.reports import pdf_report, word_report
from app.reports.charts import C_DEV, C_PAG, C_VIG, _millones, _short
from app.reports.extras import etiqueta_mes, planillas_resumen
from app.reports.indicadores import Indicadores, fecha_larga
from app.utils.numfmt import fmt_bo, fmt_pct

R, L = "r", "l"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})


def _bs(x) -> str:
    return "Bs " + fmt_bo(x)


def _tab(header, rows, widths, align, total=False, font=7.5):
    return ("table", dict(header=header, rows=rows, widths=widths, align=align, total=total, font=font))


def _corto(m: str) -> str:
    return etiqueta_mes(m)[:3] + "-" + m[2:4] if m else ""


# ------------------------------------------------------------------------------------------------ gráficos
def g_mensual(res: dict, path: Path) -> Path:
    pm = res["por_mes"]
    fig, ax = plt.subplots(figsize=(10, 4.2))
    x = np.arange(len(pm)); w = 0.38
    ax.bar(x - w / 2, pm["aprobado"], w, label="Total aprobado", color=C_VIG)
    ax.bar(x + w / 2, pm["liquido"], w, label="Líquido pagado", color=C_PAG)
    for i, v in enumerate(pm["liquido"]):
        ax.text(i + w / 2, v, _millones(v), ha="center", va="bottom", fontsize=7)
    ax.set_xticks(x); ax.set_xticklabels([etiqueta_mes(m) for m in pm["mes_planilla"]])
    ax.yaxis.set_major_formatter(FuncFormatter(_millones)); ax.grid(axis="y", alpha=.25)
    ax2 = ax.twinx(); ax2.plot(x, pm["empleados"], color=C_DEV, marker="o", label="Empleados pagados"); ax2.set_ylim(0, max(pm["empleados"]) * 1.3 + 1)
    ax2.spines["right"].set_visible(True)
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper left", frameon=False, ncol=3)
    ax.set_title("Planillas: total aprobado, líquido pagado y empleados pagados por mes", fontsize=10, loc="left")
    fig.tight_layout(); fig.savefig(path, dpi=200); plt.close(fig)
    return path


def g_matriz(res: dict, path: Path, top: int = 0) -> Path:
    """Mapa de calor MENSUAL: una fila por mes y una columna por indicador (color normalizado por columna, con el valor en cada celda)."""
    pm, mat, per = res["por_mes"], res["matriz"], res["periodos"]
    total_emp = int(mat.shape[0])
    d = pd.DataFrame({"Empleados\npagados": pm["empleados"].to_numpy(dtype=float),
                      "Empleados\nsin pago": (total_emp - pm["empleados"]).to_numpy(dtype=float),
                      "Total\naprobado": pm["aprobado"].to_numpy(dtype=float), "Retenido": pm["retenido"].to_numpy(dtype=float),
                      "Líquido\npagado": pm["liquido"].to_numpy(dtype=float), "Líquido prom.\npor empleado": pm["promedio"].to_numpy(dtype=float)},
                     index=[etiqueta_mes(m) for m in pm["mes_planilla"]])
    norm = (d - d.min()) / (d.max() - d.min()).replace(0, 1)
    fig, ax = plt.subplots(figsize=(10, 0.6 * len(d) + 2.0))
    ax.imshow(norm.to_numpy(), aspect="auto", cmap="Greens", vmin=0, vmax=1.15)
    for i in range(d.shape[0]):
        for j, c in enumerate(d.columns):
            v = d.iloc[i, j]
            txt = str(int(v)) if "Empleados" in c else fmt_bo(v, 0)
            rojo = c.startswith("Empleados\nsin") and v > 0
            ax.text(j, i, txt, ha="center", va="center", fontsize=8.5, fontweight="bold" if rojo else None,
                    color="#C00000" if rojo else ("white" if norm.iloc[i, j] > 0.7 else "#222"))
    ax.set_xticks(range(d.shape[1])); ax.set_xticklabels(d.columns, fontsize=8.5); ax.xaxis.tick_top()
    ax.set_yticks(range(d.shape[0])); ax.set_yticklabels(d.index, fontsize=9)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_title("Mapa de calor mensual de las planillas (color más intenso = mayor valor del indicador en la columna)", fontsize=9.5, loc="left", pad=34)
    fig.tight_layout(); fig.savefig(path, dpi=200); plt.close(fig)
    return path


def g_estado(res: dict, path: Path) -> Path | None:
    pe = res["por_estado"]
    if pe.empty:
        return None
    piv = pe.pivot_table(index="mes_planilla", columns="estado", values="liquido", aggfunc="sum").fillna(0)
    fig, ax = plt.subplots(figsize=(10, 3.8))
    bot = np.zeros(len(piv))
    pal = ["#548235", "#ED7D31", "#2F5597", "#7F6000", "#7030A0", "#8C8C8C"]
    for k, c in enumerate(piv.columns):
        ax.bar([etiqueta_mes(m) for m in piv.index], piv[c], bottom=bot, label=c, color=pal[k % len(pal)])
        bot += piv[c].to_numpy()
    ax.yaxis.set_major_formatter(FuncFormatter(_millones)); ax.grid(axis="y", alpha=.25); ax.legend(frameon=False, ncol=4)
    ax.set_title("Líquido pagado por mes según el estado del pago en Tesorería", fontsize=10, loc="left")
    fig.tight_layout(); fig.savefig(path, dpi=200); plt.close(fig)
    return path


def g_deuda(dp: pd.DataFrame, path: Path) -> Path:
    fig, ax = plt.subplots(figsize=(10, 3.8))
    x = np.arange(len(dp)); w = 0.38
    ax.bar(x - w / 2, dp["devengado"], w, label="Devengado (R9)", color=C_DEV)
    ax.bar(x + w / 2, dp["pagado"], w, label="Pagado (R9)", color=C_PAG)
    for i, s in enumerate(dp["saldo"]):
        if abs(s) > 0.5:
            ax.text(i, max(dp["devengado"].iloc[i], dp["pagado"].iloc[i]), f"saldo {_millones(s)}", ha="center", va="bottom", fontsize=7, color="#C00000")
    ax.set_xticks(x); ax.set_xticklabels([etiqueta_mes(m) for m in dp["mes"]])
    ax.yaxis.set_major_formatter(FuncFormatter(_millones)); ax.grid(axis="y", alpha=.25); ax.legend(frameon=False)
    ax.set_title("Servicios personales: devengado vs. pagado por mes (Reporte 9)", fontsize=10, loc="left")
    fig.tight_layout(); fig.savefig(path, dpi=200); plt.close(fig)
    return path


# ------------------------------------------------------------------------------------------------ contenido
def _omisiones(res: dict) -> pd.DataFrame:
    """Beneficiarios con meses sin pago entre su primer pago y el último mes del período."""
    mat, per = res["matriz"], res["periodos"]
    rows = []
    for ben, r in mat[per].iterrows():
        pag = [i for i, v in enumerate(r) if pd.notna(v)]
        if not pag:
            continue
        faltan = [i for i in range(pag[0], len(per)) if pd.isna(r.iloc[i])]
        if not faltan:
            continue
        interior = [i for i in faltan if i < pag[-1]]
        prom = float(np.nanmean(r.to_numpy(dtype=float)))
        rows.append(dict(beneficiario=ben, meses=[per[i] for i in faltan], interior=len(interior), final=len(faltan) - len(interior),
                         promedio=prom, estimado=prom * len(faltan)))
    return pd.DataFrame(rows).sort_values("estimado", ascending=False) if rows else pd.DataFrame(columns=["beneficiario", "meses", "interior", "final", "promedio", "estimado"])


def construir(ind: Indicadores, entidad: dict, imgs: dict) -> tuple[dict, list]:
    pl = ind.planillas
    res = planillas_resumen(pl)
    pm, per = res["por_mes"], res["periodos"]
    tot_ap, tot_ret, tot_liq = float(pl["total_autorizado"].sum()), float(pl["retenido"].sum()), float(pl["liquido"].sum())
    n_emp = int(pl["beneficiario"].nunique())
    portada = dict(entidad=entidad.get("nombre") or "ENTIDAD PÚBLICA", codigo=entidad.get("codigo_sigep", ""), logo=entidad.get("logo_path"),
                   titulo="INFORME DE PLANILLAS DE PAGO DE SUELDOS", subtitulo=f"Gestión {ind.gestion} · al {fecha_larga(ind.fecha_corte)}",
                   ciudad=entidad.get("ciudad", ""), fecha=fecha_larga(pd.Timestamp.today()), mae=entidad.get("mae", ""), cargo_mae=entidad.get("cargo_mae", ""),
                   resp_pres=entidad.get("resp_presupuesto", ""), resp_tes=entidad.get("resp_tesoreria", ""))
    B: list = []
    n = [0]

    def h1(t):
        n[0] += 1
        B.append(("h1", f"{n[0]}. {t}"))
    om = _omisiones(res)

    # 1 resumen -----------------------------------------------------------------------------------------------------------
    h1("Resumen general de las planillas")
    B.append(("p", f"Este informe analiza los pagos de planillas de sueldos registrados en el Reporte 10 (Pago a Beneficiarios, Tipo «Planilla») al {fecha_larga(ind.fecha_corte)}, "
                   f"de lo general a lo particular: totales del período, comportamiento mensual, cantidad de empleados por mes, líquido pagable por beneficiario y mes, "
                   "estado de los pagos e identificación de posibles deudas. Se excluyen los pagos anulados."))
    B.append(_tab(["Indicador", "Valor"], [["Meses con planilla", f"{len(per)} ({etiqueta_mes(per[0])} a {etiqueta_mes(per[-1])})"], ["Beneficiarios (empleados) distintos", str(n_emp)],
                                          ["Pagos de planilla registrados", str(len(pl))], ["Total aprobado (Bs)", fmt_bo(tot_ap)], ["Retenido (Bs)", fmt_bo(tot_ret)],
                                          ["Líquido pagado (Bs)", fmt_bo(tot_liq)], ["Retención sobre lo aprobado", fmt_pct(100 * tot_ret / tot_ap if tot_ap else 0, 2)]],
                  [4.5, 4.5], [L, R], font=9))
    B.append(("analisis", dict(
        interpretacion=f"En el período se aprobaron planillas por {_bs(tot_ap)}; después de retenciones ({_bs(tot_ret)}, {fmt_pct(100 * tot_ret / tot_ap if tot_ap else 0, 1)}) se pagó un líquido de {_bs(tot_liq)} a {n_emp} beneficiarios en {len(per)} meses.",
        conclusion="El volumen de planillas es el punto de partida para evaluar la regularidad del pago al personal; las secciones siguientes detallan su comportamiento mes a mes y por beneficiario.",
        recomendacion=["Verificar que la retención (aportes laborales, RC-IVA y otros) coincida con las planillas de cargas sociales presentadas.",
                       "Conciliar cada mes el total aprobado de planilla con el devengado de servicios personales del Reporte 9."])))

    # 2 panorama mensual --------------------------------------------------------------------------------------------------
    h1("Panorama mensual: lo aprobado, retenido y pagado")
    rows = [[etiqueta_mes(r.mes_planilla), str(int(r.empleados)), str(int(r.pagos)), fmt_bo(r.aprobado), fmt_bo(r.retenido), fmt_bo(r.liquido), fmt_pct(r.retencion_pct, 1),
             fmt_bo(r.promedio), "" if pd.isna(r.var_liquido) else ("+" if r.var_liquido > 0 else "") + fmt_bo(r.var_liquido)] for r in pm.itertuples()]
    rows.append(["TOTAL", "", str(len(pl)), fmt_bo(tot_ap), fmt_bo(tot_ret), fmt_bo(tot_liq), fmt_pct(100 * tot_ret / tot_ap if tot_ap else 0, 1), "", ""])
    B.append(_tab(["Mes", "Empleados", "Pagos", "Total aprobado", "Retenido", "Líquido pagado", "% Ret.", "Líquido prom./empleado", "Var. vs. mes anterior"], rows,
                  [1.9, 1.3, 1.0, 1.9, 1.7, 1.9, 1.0, 1.9, 1.8], [L, R, R, R, R, R, R, R, R], total=True, font=7.5))
    mx, mn = pm.loc[pm["liquido"].idxmax()], pm.loc[pm["liquido"].idxmin()]
    var = ""
    if len(pm) > 1:
        v = pm["liquido"].iloc[-1] - pm["liquido"].iloc[-2]
        var = f" El último mes ({etiqueta_mes(pm['mes_planilla'].iloc[-1])}) {'aumentó' if v > 0 else 'disminuyó'} {_bs(abs(v))} respecto del anterior."
    B.append(("analisis", dict(
        interpretacion=f"El mes de mayor pago fue {etiqueta_mes(mx['mes_planilla'])} ({_bs(mx['liquido'])}) y el menor {etiqueta_mes(mn['mes_planilla'])} ({_bs(mn['liquido'])}). "
                       f"El líquido promedio por empleado osciló entre {_bs(pm['promedio'].min())} y {_bs(pm['promedio'].max())}.{var}",
        conclusion=("La planilla es estable entre meses." if (pm["liquido"].max() - pm["liquido"].min()) <= 0.15 * pm["liquido"].max() else
                    "Hay variaciones significativas entre meses que deben explicarse (altas, bajas, bonos, pagos retrasados o planillas complementarias)."),
        recomendacion=["Documentar las causas de cada variación mensual superior al 10% (altas, bajas, incrementos, bonos).",
                       "Mantener un calendario fijo de pago de sueldos y comunicarlo a Tesorería para asegurar disponibilidad de caja."])))
    if "mensual" in imgs:
        B.append(("img", imgs["mensual"], 17.0, "Gráfico 1. Total aprobado, líquido pagado y empleados pagados por mes."))
        B.append(("analisis", dict(interpretacion="Las barras comparan lo aprobado con el líquido efectivamente pagado; la línea muestra cuántos empleados recibieron pago cada mes. "
                                                  "La distancia entre ambas barras es la retención.",
                                   conclusion="Una caída simultánea de la línea de empleados y del líquido indica ausencia de pago a parte del personal, no solo menor monto.",
                                   recomendacion=["Revisar los meses donde la línea de empleados desciende respecto del mes anterior."])))

    # 3 empleados por mes -------------------------------------------------------------------------------------------------
    h1("Cantidad de empleados por mes")
    mat = res["matriz"]
    rows, prev = [], set()
    for m in per:
        cur = set(mat.index[mat[m].notna()])
        nuevos, faltan = (cur - prev) if prev else set(), (prev - cur) if prev else set()
        rows.append([etiqueta_mes(m), str(len(cur)), str(len(nuevos)) if prev else "—", str(len(faltan)) if prev else "—",
                     ", ".join(sorted(_short(x, 28) for x in faltan))[:120] if faltan else ""])
        prev = cur
    B.append(_tab(["Mes", "Empleados pagados", "Nuevos vs. mes anterior", "No pagados vs. mes anterior", "Empleados que no figuran en el mes"], rows, [2.0, 1.8, 2.0, 2.2, 6.0],
                  [L, R, R, R, L], font=8))
    cambios = sum(1 for r in rows if r[3] not in ("—", "0"))
    B.append(("analisis", dict(
        interpretacion=f"El número de empleados pagados por mes va de {int(pm['empleados'].min())} a {int(pm['empleados'].max())}. "
                       + (f"En {cambios} mes(es) hay empleados pagados el mes anterior que no figuran en el siguiente." if cambios else "No hay empleados que dejen de figurar entre un mes y otro."),
        conclusion=("La dotación pagada es constante." if not cambios else "Hay empleados que dejaron de ser pagados en algún mes: pueden ser bajas legítimas o pagos pendientes (ver sección de deudas)."),
        recomendacion=["Contrastar con Recursos Humanos las bajas y altas del mes; todo empleado vigente sin pago debe regularizarse de inmediato."])))

    # 4 líquido por beneficiario y mes ------------------------------------------------------------------------------------
    B.append(("orient", "landscape"))
    h1("Líquido pagable por beneficiario y mes")
    hd = ["Nombre o Razón Social"] + [etiqueta_mes(m) for m in per] + ["Total líquido", "Meses pagados"]
    mm = mat.sort_values("total", ascending=False)
    rows = [[_short(i, 40)] + ["" if pd.isna(r[m]) else fmt_bo(r[m]) for m in per] + [fmt_bo(r["total"]), f"{int(r['meses_pagados'])} de {len(per)}"] for i, r in mm.iterrows()]
    rows.append(["SUBTOTAL / TOTAL"] + [fmt_bo(mat[m].sum()) for m in per] + [fmt_bo(mat["total"].sum()), ""])
    wv = [5.6] + [2.3] * len(per) + [2.4, 2.0]
    sc = min(1.0, 24.5 / sum(wv))
    B.append(_tab(hd, rows, [w * sc for w in wv], [L] + [R] * (len(per) + 1) + ["c"], total=True, font=7))
    top = mm.head(3)
    B.append(("analisis", dict(
        interpretacion=f"Cada fila es un beneficiario y cada columna un mes; la celda vacía significa que no hay pago registrado ese mes. El subtotal por mes coincide con el líquido pagado del cuadro mensual. "
                       f"Los mayores montos acumulados corresponden a {', '.join(f'{i} ({_bs(r.total)})' for i, r in top.iterrows())}.",
        conclusion=(f"{len(om)} beneficiario(s) tienen meses sin pago dentro del período." if len(om) else "Todos los beneficiarios tienen pago en todos los meses en que figuran."),
        recomendacion=["Revisar las celdas vacías una por una: confirmar baja, licencia sin goce o pago pendiente.", "Verificar los montos atípicos (muy altos o muy bajos) contra la planilla aprobada."])))
    if "matriz" in imgs:
        B.append(("img", imgs["matriz"], 18.0, "Gráfico 2. Mapa de calor mensual: empleados pagados y sin pago, aprobado, retenido y líquido por mes."))
        B.append(("analisis", dict(interpretacion="Cada fila es un mes y cada columna un indicador; el color más intenso señala el mayor valor de esa columna. "
                                                  "En «Empleados sin pago» los números en rojo son empleados que figuran en otros meses pero no fueron pagados en ese mes.",
                                   conclusion="El mapa permite ubicar de un vistazo los meses con menor cobertura de pago o con variaciones fuertes de monto.",
                                   recomendacion=["Revisar primero los meses con empleados sin pago y luego la lista nominal de beneficiarios con meses sin pago (sección de deudas)."])))
    B.append(("orient", "portrait"))

    # 5 estado de pago ----------------------------------------------------------------------------------------------------
    h1("Estado de pago de las planillas")
    pe = res["por_estado"]
    rows = [[etiqueta_mes(r.mes_planilla), str(r.estado), str(int(r.pagos)), fmt_bo(r.liquido)] for r in pe.itertuples()]
    B.append(_tab(["Mes", "Estado del pago en Tesorería", "Pagos", "Líquido (Bs)"], rows, [3.0, 5.0, 2.0, 3.5], [L, L, R, R], font=8))
    no_conc = pe[~pe["estado"].str.upper().str.contains("CONCILIADO")]
    B.append(("analisis", dict(
        interpretacion=("Todos los pagos de planilla figuran CONCILIADOS en Tesorería." if no_conc.empty else
                        f"{int(no_conc['pagos'].sum())} pago(s) por {_bs(no_conc['liquido'].sum())} aún no figuran como conciliados ({', '.join(sorted(no_conc['estado'].unique()))})."),
        conclusion=("El ciclo de pago de planillas está cerrado." if no_conc.empty else "Existen pagos de planilla sin conciliar; el empleado podría no haber recibido el dinero."),
        recomendacion=["Conciliar con el banco los pagos pendientes y registrar la fecha de conciliación.", "Revisar semanalmente los pagos en estado distinto de CONCILIADO."])))
    ge = imgs.get("estado")
    if ge:
        B.append(("img", ge, 16.0, "Gráfico 3. Líquido pagado por mes según estado del pago."))
        B.append(("analisis", dict(interpretacion="Cada barra se divide según el estado de los pagos de ese mes.", conclusion="La proporción distinta de «conciliado» es el monto que aún no tiene confirmación bancaria.",
                                   recomendacion=["Dar seguimiento a los montos no conciliados antes del cierre mensual."])))
    ck = pl[pl["nro_cheque"].notna()]
    if len(ck):
        g = ck.groupby(ck["ck_estado"].fillna("SIN ESTADO")).agg(cheques=("nro_cheque", "count"), liquido=("liquido", "sum")).reset_index()
        B.append(("h2", "Cheques de planilla (Reporte 8, grupo PLA)"))
        B.append(_tab(["Estado del cheque", "Cheques", "Líquido (Bs)"], [[r.ck_estado, str(int(r.cheques)), fmt_bo(r.liquido)] for r in g.rename(columns={"ck_estado": "ck_estado"}).itertuples()]
                      if "ck_estado" in g else [], [5, 2, 3.5], [L, R, R], font=8))
        sc_ = int((ck["ck_estado"].fillna("") != "CONCILIADO").sum())
        B.append(("analisis", dict(interpretacion=f"{len(ck)} pagos de planilla se relacionaron con un cheque del Reporte 8 por su Nro. de Pago; {sc_} no están conciliados.",
                                   conclusion="Un cheque entregado y no conciliado indica que el beneficiario aún no cobró." if sc_ else "Todos los cheques relacionados están conciliados.",
                                   recomendacion=["Notificar a los beneficiarios con cheques sin cobrar y evaluar la anulación de los cheques vencidos."])))

    # 6 deudas -------------------------------------------------------------------------------------------------------------
    h1("Identificación de deudas y pagos pendientes")
    B.append(("h2", "Beneficiarios con meses sin pago"))
    if len(om):
        rows = [[_short(r.beneficiario, 40), ", ".join(etiqueta_mes(m) for m in r.meses), str(len(r.meses)), "Sí" if r.interior else "Al cierre", fmt_bo(r.promedio), fmt_bo(r.estimado)] for r in om.itertuples()]
        rows.append(["TOTAL ESTIMADO", "", str(int(sum(len(m) for m in om["meses"]))), "", "", fmt_bo(om["estimado"].sum())])
        B.append(_tab(["Beneficiario", "Meses sin pago", "N°", "¿Entre meses pagados?", "Líquido promedio", "Pendiente estimado (Bs)"], rows, [4.6, 4.0, 0.9, 1.8, 2.0, 2.4], [L, L, R, "c", R, R], total=True, font=7.5))
        B.append(("analisis", dict(
            interpretacion=f"{len(om)} beneficiario(s) no tienen pago en uno o más meses en que correspondería. El pendiente estimado es {_bs(om['estimado'].sum())}, calculado con el líquido promedio de cada beneficiario "
                           "(es una referencia: la deuda real depende de su situación laboral).",
            conclusion="Existen indicios de pagos de sueldos no realizados. Si el empleado estuvo vigente, el monto constituye deuda por sueldos y cargas sociales.",
            recomendacion=["Verificar con Recursos Humanos si cada empleado listado estuvo vigente en los meses sin pago.", "Registrar y pagar los sueldos adeudados de inmediato; el retraso genera responsabilidad y reclamos laborales.",
                           "Incluir las deudas confirmadas en el cierre de gestión (devengado no pagado de servicios personales)."])))
    else:
        B.append(("p", "No se identificaron beneficiarios con meses sin pago dentro del período analizado."))
        B.append(("analisis", dict(interpretacion="Todos los beneficiarios aparecen pagados en cada mes desde su primer pago.", conclusion="No hay indicios de deuda de sueldos con base en el Reporte 10.",
                                   recomendacion=["Mantener el control mensual de la matriz beneficiario × mes."])))
    dp = ind.deuda_personal
    if len(dp):
        B.append(("h2", "Servicios personales: devengado vs. pagado (Reporte 9)"))
        rows = [[etiqueta_mes(r.mes), fmt_bo(r.devengado), fmt_bo(r.pagado), fmt_bo(r.saldo), "DEUDA" if r.saldo > 1 else "OK"] for r in dp.itertuples()]
        rows.append(["TOTAL", fmt_bo(dp["devengado"].sum()), fmt_bo(dp["pagado"].sum()), fmt_bo(dp["saldo"].sum()), ""])
        B.append(_tab(["Mes de aprobación", "Devengado", "Pagado", "Saldo por pagar", "Situación"], rows, [3.4, 3.2, 3.2, 3.2, 2.0], [L, R, R, R, "c"], total=True, font=8))
        sd = float(dp["saldo"].sum())
        B.append(("analisis", dict(
            interpretacion=f"En servicios personales (grupo 1) el devengado total es {_bs(dp['devengado'].sum())} y el pagado {_bs(dp['pagado'].sum())}; " + (f"el saldo devengado por pagar es {_bs(sd)}." if sd > 1 else "no hay saldo devengado por pagar."),
            conclusion=("Existe deuda devengada de servicios personales pendiente de pago." if sd > 1 else "Lo devengado en servicios personales está pagado."),
            recomendacion=["Priorizar el pago de los devengados de sueldos pendientes por fuente y organismo.", "Evitar devengar sueldos sin disponibilidad financiera confirmada."])))
        if "deuda" in imgs:
            B.append(("img", imgs["deuda"], 16.0, "Gráfico 4. Devengado vs. pagado de servicios personales por mes."))
            B.append(("analisis", dict(interpretacion="Las barras muestran lo devengado y lo pagado cada mes; el rótulo rojo indica el saldo por pagar.", conclusion="Un devengado mayor al pagado es deuda en formación.",
                                       recomendacion=["Pagar dentro del mismo mes en que se devenga el sueldo."])))

    # 7 conclusión y recomendación ------------------------------------------------------------------------------------------
    h1("Conclusión y recomendación final")
    conc = [f"Se pagó un líquido de {_bs(tot_liq)} en {len(per)} meses a {n_emp} beneficiarios (retención {fmt_pct(100 * tot_ret / tot_ap if tot_ap else 0, 1)} de lo aprobado).",
            (f"Se identificaron {len(om)} beneficiario(s) con meses sin pago; el pendiente estimado es {_bs(om['estimado'].sum())}." if len(om) else "No se identificaron beneficiarios con meses sin pago."),
            ("Hay pagos de planilla sin conciliar en Tesorería." if len(no_conc) else "Todos los pagos de planilla están conciliados."),
            (f"El saldo devengado por pagar de servicios personales es {_bs(float(dp['saldo'].sum()))}." if len(dp) and dp["saldo"].sum() > 1 else "No hay saldo devengado por pagar en servicios personales según el Reporte 9.")]
    B.append(("h2", "Conclusión"))
    B.append(("bullets", conc))
    B.append(("h2", "Recomendación"))
    B.append(("bullets", ["Regularizar de inmediato los sueldos de los beneficiarios sin pago que estuvieron vigentes y registrar su pago.",
                          "Conciliar con el banco los pagos de planilla y los cheques no cobrados antes de cada cierre mensual.",
                          "Mantener cada mes el control beneficiario × mes de este informe y conciliarlo con Recursos Humanos.",
                          "Pagar los sueldos dentro del mes de su devengado para no generar deuda flotante de servicios personales."]))
    B.append(("firmas", [(entidad.get("resp_tesoreria", ""), "Responsable de Tesorería"), (entidad.get("resp_presupuesto", ""), "Responsable de Presupuestos"),
                         (entidad.get("mae", ""), entidad.get("cargo_mae") or "Máxima Autoridad Ejecutiva")]))
    return portada, B


def generar(ind: Indicadores, entidad: dict, carpeta: Path, tag: str, word: bool = True, pdf: bool = True) -> list[Path]:
    carpeta = Path(carpeta); carpeta.mkdir(parents=True, exist_ok=True)
    if ind.planillas is None or ind.planillas.empty:
        return []
    res = planillas_resumen(ind.planillas)
    gd = carpeta / "graficos"; gd.mkdir(exist_ok=True)
    imgs = {"mensual": g_mensual(res, gd / "g_pl_mensual.png"), "matriz": g_matriz(res, gd / "g_pl_matriz.png")}
    e = g_estado(res, gd / "g_pl_estado.png")
    if e:
        imgs["estado"] = e
    if len(ind.deuda_personal):
        imgs["deuda"] = g_deuda(ind.deuda_personal, gd / "g_pl_deuda.png")
    portada, bloques = construir(ind, entidad, imgs)
    out = []
    if word:
        out.append(word_report.generar_docx(carpeta / f"Informe_Planillas_{tag}.docx", portada, bloques))
    if pdf:
        out.append(pdf_report.generar_pdf(carpeta / f"Informe_Planillas_{tag}.pdf", portada, bloques))
    return out
