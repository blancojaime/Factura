"""Interpretación, conclusión y recomendaciones (estrategia de ejecución) para cada tabla del informe.

Los textos se redactan a partir de los datos reales de cada cuadro; la referencia de ritmo es la ejecución lineal esperada
a la fecha de corte (% del año transcurrido). Son orientaciones de gestión: no reemplazan el criterio del responsable ni la normativa vigente.
"""
from __future__ import annotations

import pandas as pd

from app.reports.indicadores import Indicadores
from app.utils.numfmt import fmt_bo, fmt_pct


def _bs(x) -> str:
    return "Bs " + fmt_bo(x)


def _n(df: pd.DataFrame, col: str = "pres_vigente") -> float:
    return float(df[col].sum()) if len(df) else 0.0


def _nombre(r, cod="cat_prg", desc="desc_cat_prg") -> str:
    d = str(r[desc]).strip() if desc in r and pd.notna(r[desc]) else ""
    return f"{r[cod]} {d}".strip()


def _ritmo_txt(ind: Indicadores) -> str:
    return (f"A la fecha de corte ha transcurrido el {fmt_pct(ind.ritmo, 1)} del año; con ejecución lineal, el devengado esperado sería de ese orden")


def _veredicto(pct_dev: float, ritmo: float) -> str:
    gap = pct_dev - ritmo
    if gap >= 5:
        return "por encima del ritmo esperado"
    if gap >= -5:
        return "en línea con el ritmo esperado"
    if gap >= -20:
        return "moderadamente por debajo del ritmo esperado"
    return "claramente por debajo del ritmo esperado"


def _pareto(df: pd.DataFrame, col: str, frac: float = 0.8) -> int:
    s = df[col].clip(lower=0).sort_values(ascending=False)
    tot = s.sum()
    if tot <= 0:
        return 0
    return int((s.cumsum() < tot * frac).sum() + 1)


def _rezago(df: pd.DataFrame, ritmo: float) -> pd.DataFrame:
    """Elementos con presupuesto y ejecución inferior a la mitad del ritmo esperado."""
    return df[(df["pres_vigente"] > 0) & (df["pct_dev"] < ritmo * 0.5)]


def _nombres(df: pd.DataFrame, fn, k: int = 3) -> str:
    return "; ".join(fn(r) for _, r in df.head(k).iterrows())


# ------------------------------------------------------------------------------------------------------ 1. Programas
def programa(ind: Indicadores) -> dict:
    d = ind.por_programa
    t = ind.totales
    if d.empty:
        return {}
    top = d.sort_values("pres_vigente", ascending=False).iloc[0]
    low = d[d["pres_vigente"] > 0].sort_values("pct_dev").iloc[0]
    rez = _rezago(d, ind.ritmo).sort_values("saldo_devengar", ascending=False)
    sin = d[(d["pres_vigente"] > 0) & (d["devengado"] == 0)]
    fn = lambda r: f"{r['programa']} {str(r['desc_programa']).strip()} ({fmt_pct(r['pct_dev'], 1)})"        # noqa: E731
    interp = (f"El presupuesto vigente de {_bs(t['pres_vigente'])} se distribuye en {len(d)} programas. El mayor es {_nombre(top, 'programa', 'desc_programa')} con "
              f"{fmt_pct(100 * top['pres_vigente'] / t['pres_vigente'] if t['pres_vigente'] else 0, 1)} del total y una ejecución devengada del {fmt_pct(top['pct_dev'], 1)}. "
              f"El de menor ejecución es {_nombre(low, 'programa', 'desc_programa')} ({fmt_pct(low['pct_dev'], 1)}). {_ritmo_txt(ind)}: {fmt_pct(ind.ritmo, 1)}, "
              f"frente a una ejecución global de {fmt_pct(t['pct_dev'], 1)}.")
    concl = (f"La ejecución global está {_veredicto(t['pct_dev'], ind.ritmo)}. "
             + (f"Programas con avance inferior a la mitad del ritmo esperado: {len(rez)} de {len(d)}, que concentran {_bs(rez['saldo_devengar'].sum())} de saldo por devengar "
                f"({fmt_pct(100 * rez['saldo_devengar'].sum() / t['saldo_devengar'] if t['saldo_devengar'] else 0, 1)} del saldo total). " if len(rez) else "Ningún programa presenta un rezago severo respecto del ritmo esperado. ")
             + (f"Programas con presupuesto y sin devengado: {len(sin)} ({_bs(sin['pres_vigente'].sum())})." if len(sin) else ""))
    reco = []
    if len(rez):
        reco.append(f"Priorizar la gestión de los programas con mayor saldo y menor avance: {_nombres(rez, fn)}. Definir para cada uno un cronograma mensual de contrataciones, responsables y metas de devengado.")
    reco.append(f"Dar seguimiento semanal a la cadena preventivo → compromiso → devengado: hay {_bs(t['preventivo'] - t['devengado'])} preventivados que aún no se devengan; acelerar la recepción y conformidad de bienes y servicios para convertirlos en devengado.")
    if len(sin):
        reco.append("Para los programas sin ejecución, verificar si su programación sigue vigente; de no serlo, evaluar la reformulación o la reasignación de saldos mediante las modificaciones presupuestarias que permita la normativa.")
    reco.append("Mantener la ejecución mensual cercana a la lineal para evitar la concentración de pagos al cierre de la gestión.")
    return {"interpretacion": interp, "conclusion": concl, "recomendacion": reco}


# ------------------------------------------------------------------------------------------------------ 2. Categorías programáticas
def categoria(ind: Indicadores) -> dict:
    d = ind.por_cat
    t = ind.totales
    n80 = _pareto(d, "saldo_devengar")
    top = d.sort_values("saldo_devengar", ascending=False).head(3)
    sin = d[(d["pres_vigente"] > 0) & (d["devengado"] == 0)]
    rez = _rezago(d, ind.ritmo)
    proy = d[d["cat_prg"].str.split(".").str[1] != "0"]
    act = d[d["cat_prg"].str.split(".").str[1] == "0"]
    pp = f"{fmt_pct(proy['pct_dev'].mul(proy['pres_vigente']).sum() / proy['pres_vigente'].sum() if proy['pres_vigente'].sum() else 0, 1)}"
    pa = f"{fmt_pct(act['pct_dev'].mul(act['pres_vigente']).sum() / act['pres_vigente'].sum() if act['pres_vigente'].sum() else 0, 1)}"
    fn = lambda r: f"{r['cat_prg']} {str(r['desc_cat_prg']).strip()[:60]} (saldo {_bs(r['saldo_devengar'])})"   # noqa: E731
    interp = (f"Se analizan {len(d)} categorías programáticas (PRG.PRY.ACT), de las cuales {len(proy)} son proyectos ({_bs(proy['pres_vigente'].sum())} vigentes, ejecución ponderada {pp}) y "
              f"{len(act)} son actividades ({_bs(act['pres_vigente'].sum())}, ejecución ponderada {pa}). El saldo por devengar está concentrado: {n80} categorías explican el 80 % del saldo "
              f"({_bs(t['saldo_devengar'])}). Las de mayor saldo son: {_nombres(top, fn)}.")
    concl = (f"Categorías con avance inferior a la mitad del ritmo esperado ({fmt_pct(ind.ritmo, 1)}): {len(rez)}. Categorías con presupuesto ({_bs(sin['pres_vigente'].sum())}) y sin devengado: {len(sin)}. " + ("Los proyectos ejecutan menos que las actividades de funcionamiento, lo que es habitual por el tiempo de contratación y obra; requiere seguimiento específico. "
                                            if (proy['pres_vigente'].sum() and act['pres_vigente'].sum() and proy['devengado'].sum() / proy['pres_vigente'].sum() < act['devengado'].sum() / act['pres_vigente'].sum()) else ""))
    reco = [f"Concentrar el seguimiento en las {n80} categorías que explican el 80 % del saldo por devengar; el resto puede monitorearse de forma agregada."]
    if len(proy):
        reco.append("En los proyectos con bajo avance o sin devengado: confirmar el estado del proceso de contratación (convocatoria, adjudicación, contrato, orden de proceder) y fijar fechas de hito; si no se contratarán en la gestión, reprogramar oportunamente.")
    if len(act):
        reco.append("En las actividades de funcionamiento con bajo avance: revisar si el gasto es recurrente (servicios básicos, materiales) y programarlo mensualmente.")
    if len(sin):
        reco.append(f"Revisar las categorías sin ejecución ({_nombres(sin.sort_values('pres_vigente', ascending=False), lambda r: str(r['cat_prg']), 4)}…): justificar su saldo o proponer su reasignación.")
    return {"interpretacion": interp, "conclusion": concl, "recomendacion": reco}


# ------------------------------------------------------------------------------------------------------ 3. Categoría × fuente/organismo
def cat_fuente_org(ind: Indicadores) -> dict:
    d = ind.cat_fte_org
    t = ind.totales
    if d.empty:
        return {}
    fo = ind.por_fuente_org.sort_values("saldo_devengar", ascending=False)
    rez = _rezago(d, ind.ritmo)
    multi = d.groupby("cat_prg")["fte"].nunique()
    n_multi = int((multi > 1).sum())
    sin = d[(d["pres_vigente"] > 0) & (d["devengado"] == 0)]
    top = fo.iloc[0]
    interp = (f"El presupuesto se financia con {len(fo)} combinaciones de fuente y organismo, repartidas en {len(d)} filas categoría–fuente–organismo; en {n_multi} categoría(s) concurre más de una fuente. "
              f"La combinación con mayor saldo por devengar es {top['nombre']} ({_bs(top['saldo_devengar'])}, ejecución {fmt_pct(top['pct_dev'], 1)}). "
              f"Filas con avance inferior a la mitad del ritmo esperado: {len(rez)}; filas con presupuesto ({_bs(sin['pres_vigente'].sum())}) y sin devengado: {len(sin)}.")
    concl = ("Las diferencias de ejecución entre fuentes indican que parte de los saldos depende de condiciones propias de cada financiamiento (plazos, transferencias, contrapartes) "
             f"y no solo de la gestión de la categoría. La fuente-organismo con menor avance relativo es {fo[fo['pres_vigente'] > 0].sort_values('pct_dev').iloc[0]['nombre']} ({fmt_pct(fo[fo['pres_vigente'] > 0].sort_values('pct_dev').iloc[0]['pct_dev'], 1)}).")
    reco = ["Priorizar la ejecución de las fuentes con mayor saldo y menor avance, verificando para cada una las condiciones, plazos y requisitos de rendición que le apliquen.",
            "Coordinar con Tesorería la disponibilidad real de recursos por fuente y organismo antes de comprometer, para evitar compromisos sin respaldo de caja.",
            "En categorías con varias fuentes, definir qué fuente financia primero cada gasto para no dejar saldos pequeños dispersos en fuentes de uso restringido."]
    if len(sin):
        reco.append("Revisar las filas con presupuesto y sin devengado: confirmar si el financiamiento fue efectivamente transferido o si corresponde reformular.")
    return {"interpretacion": interp, "conclusion": concl, "recomendacion": reco}


# ------------------------------------------------------------------------------------------------------ 4. Partidas
def partidas(ind: Indicadores) -> dict:
    d = ind.por_partida
    g = ind.por_grupo
    t = ind.totales
    if d.empty:
        return {}
    sin = d[(d["pres_vigente"] > 0) & (d["devengado"] == 0)]
    sobre = d[d["devengado"] > d["pres_vigente"] + 0.01]
    top = d.sort_values("saldo_devengar", ascending=False).head(3)
    cap = g[g["grupo_gasto"].isin(["4", "5"])]
    per = g[g["grupo_gasto"] == "1"]
    fn = lambda r: f"{r['objeto']} {str(r['desc_objeto']).strip()[:50]} ({_bs(r['saldo_devengar'])})"          # noqa: E731
    interp = (f"Se presentan {len(d)} partidas del clasificador por objeto del gasto. Las de mayor saldo por devengar son: {_nombres(top, fn)}. "
              + (f"El grupo 1000 (servicios personales) ejecuta el {fmt_pct(per['pct_dev'].iloc[0], 1)} de su presupuesto y los activos reales/financieros (grupos 4000–5000) el "
                 f"{fmt_pct(100 * cap['devengado'].sum() / cap['pres_vigente'].sum() if cap['pres_vigente'].sum() else 0, 1)}. " if len(per) and len(cap) else "")
              + f"Partidas con presupuesto ({_bs(sin['pres_vigente'].sum())}) y sin devengado: {len(sin)}.")
    concl = (("Existen partidas con devengado superior al presupuesto vigente (" + ", ".join(sobre['objeto'].head(4)) + "): debe verificarse su regularización presupuestaria. " if len(sobre) else "No se observan partidas con devengado superior al presupuesto vigente. ")
             + f"El avance global está {_veredicto(t['pct_dev'], ind.ritmo)}"
             + ("; el rezago se concentra en las partidas de mayor saldo señaladas arriba." if t["pct_dev"] < ind.ritmo - 5 else "."))
    reco = ["Las partidas de gasto recurrente (sueldos, servicios básicos, materiales) deben ejecutarse de manera lineal; las desviaciones son señales de errores de programación o de documentos pendientes de registro.",
            "En partidas de activos reales y obras: adelantar los procesos de contratación y planificar los pagos por avance, para evitar concentrar el devengado en los últimos meses.",
            "Revisar las partidas sin movimiento para reasignar el saldo a partidas con déficit o con necesidades comprobadas, conforme al procedimiento de modificaciones presupuestarias."]
    if len(sobre):
        reco.insert(0, "Regularizar de inmediato las partidas sobre-ejecutadas mediante traspaso o modificación presupuestaria antes de nuevos compromisos.")
    return {"interpretacion": interp, "conclusion": concl, "recomendacion": reco}


# ------------------------------------------------------------------------------------------------------ 5. Detalle por C-31
def detalle(ind: Indicadores) -> dict:
    d = ind.detalle
    if d.empty:
        return {}
    pag = d[d["imp_pago"].fillna(0) > 0]
    n_tr = int((pag["medio_pago"] == "Transferencia").sum())
    n_ch = int((pag["medio_pago"] == "Cheque / otro medio").sum())
    m_tr = float(pag.loc[pag["medio_pago"] == "Transferencia", "imp_pago"].sum())
    m_ch = float(pag.loc[pag["medio_pago"] == "Cheque / otro medio", "imp_pago"].sum())
    benef = pag[pag["tes_beneficiario"].notna()].groupby("tes_beneficiario")["imp_pago"].sum().sort_values(ascending=False)
    top3 = benef.head(3).sum() / benef.sum() * 100 if benef.sum() else 0
    nd = int(d["clave_c31"].nunique())
    dias = (pd.to_datetime(pag["tes_fecha_pago"]) - pd.to_datetime(pag["fecha_aprobacion"])).dt.days.dropna() if "tes_fecha_pago" in pag else pd.Series(dtype=float)
    sip = d[d["prg"] == "SIP"]
    interp = (f"El detalle reúne {len(d)} líneas de ejecución en {nd} comprobantes C-31 (devengados y pagos). Los pagos suman {_bs(pag['imp_pago'].sum())}: "
              f"{n_tr} por transferencia ({_bs(m_tr)}) y {n_ch} por cheque u otro medio ({_bs(m_ch)}). "
              + (f"Los tres mayores beneficiarios concentran el {fmt_pct(top3, 1)} de lo pagado con identificación en Tesorería. " if len(benef) else "")
              + (f"El plazo mediano entre la aprobación del documento y la fecha de pago es de {int(dias.median())} días. " if len(dias) and dias.median() >= 0 else "")
              + (f"Se incluyen {len(sip)} pagos SIP (sin imputación presupuestaria) por {_bs(sip['imp_pago'].sum())}." if len(sip) else ""))
    concl = (f"El {fmt_pct(100 * m_tr / (m_tr + m_ch) if (m_tr + m_ch) else 0, 1)} del monto pagado se realiza por transferencia electrónica, lo que facilita la trazabilidad; "
             + (f"los pagos por cheque u otro medio ({_bs(m_ch)}) no figuran en el reporte de Tesorería de transferencias y requieren verificación documental. " if m_ch else "")
             + ("Los pagos SIP deben regularizarse presupuestariamente." if len(sip) else ""))
    reco = ["Promover el pago por transferencia electrónica en todos los casos posibles para mejorar la trazabilidad y reducir riesgos de manejo de cheques.",
            "Conciliar mensualmente el Reporte 9 con el Reporte 10: investigar pagos sin registro de Tesorería y comprobantes con importes distintos.",
            "Reducir el tiempo entre devengado y pago: priorizar los devengados antiguos pendientes de pago y programar fechas de pago por proveedor."]
    if len(sip):
        reco.append("Regularizar los pagos SIP con el preventivo y compromiso correspondientes y documentar su respaldo; evitar nuevos pagos sin imputación.")
    return {"interpretacion": interp, "conclusion": concl, "recomendacion": reco}


# ------------------------------------------------------------------------------------------------------ complementarios
def grupo(ind: Indicadores) -> dict:
    g = ind.por_grupo
    if g.empty:
        return {}
    top = g.sort_values("pres_vigente", ascending=False).iloc[0]
    low = g[g["pres_vigente"] > 0].sort_values("pct_dev").iloc[0]
    interp = (f"El grupo de mayor presupuesto es {top['grupo_gasto']}000 {top['nombre']} ({_bs(top['pres_vigente'])}, ejecución {fmt_pct(top['pct_dev'], 1)}). "
              f"El de menor ejecución es {low['grupo_gasto']}000 {low['nombre']} ({fmt_pct(low['pct_dev'], 1)}).")
    concl = f"El grupo con menor avance ({low['nombre'].lower()}, {fmt_pct(low['pct_dev'], 1)}) es el que más condiciona la ejecución total, frente a un ritmo esperado de {fmt_pct(ind.ritmo, 1)}."
    reco = [f"Centrar el seguimiento del grupo {low['grupo_gasto']}000 ({low['nombre']}) con metas mensuales de devengado.",
            "Mantener los grupos de gasto recurrente al ritmo lineal y reservar la capacidad de gestión para los procesos de mayor monto."]
    return {"interpretacion": interp, "conclusion": concl, "recomendacion": reco}


def libretas(ind: Indicadores) -> dict:
    d = ind.por_libreta
    if d.empty:
        return {}
    tot = d["pagado"].sum()
    top = d.iloc[0]
    sin = d[d["denominacion"].str.startswith("(sin")]
    interp = (f"Los pagos del Reporte 9 ({_bs(tot)}) se realizaron desde {len(d)} libretas; la principal es {top['libreta']} {top['denominacion']} con "
              f"{fmt_pct(100 * top['pagado'] / tot if tot else 0, 1)} del total.")
    concl = ("Los pagos están concentrados en pocas libretas, lo que simplifica su conciliación bancaria. " if len(d) <= 5 or top['pagado'] / tot > 0.5 else "Los pagos están distribuidos entre varias libretas. ") + \
            (f"{len(sin)} libreta(s) aún no tienen denominación registrada." if len(sin) else "")
    reco = ["Conciliar mensualmente el saldo de cada libreta con el extracto bancario y con los pagos de este cuadro.",
            "Mantener actualizada la denominación de cada libreta en Configuración para que los informes sean legibles."]
    return {"interpretacion": interp, "conclusion": concl, "recomendacion": reco}


def sip(ind: Indicadores) -> dict:
    s = ind.sip
    if not (s["registros"] or s["anulados"]):
        return {}
    interp = (f"Tesorería registra {s['registros']} pagos sin imputación presupuestaria vigentes por {_bs(s['monto'])} y {s['anulados']} anulado(s) ({_bs(s['monto_anulado'])}). "
              "No figuran en el Reporte 9 porque carecen de preventivo y compromiso.")
    concl = "Los gastos SIP evidencian pagos realizados antes de completar el ciclo presupuestario; su volumen debe mantenerse en cero salvo casos excepcionales y justificados."
    reco = ["Regularizar cada pago SIP con la documentación de respaldo y el registro presupuestario correspondiente.",
            "Establecer un control previo: ningún pago sin preventivo y compromiso aprobados.", "Analizar las causas más frecuentes (urgencias, falta de programación) y corregirlas en la programación operativa."]
    return {"interpretacion": interp, "conclusion": concl, "recomendacion": reco}


def pendientes(ind: Indicadores) -> dict:
    p = ind.pendientes
    t = ind.totales
    if p.empty:
        return {}
    interp = (f"Hay {len(p)} devengados con saldo por pagar de {_bs(p['saldo_pendiente'].sum())}; el mayor es el comprobante {p.iloc[0]['clave_base']} por {_bs(p.iloc[0]['saldo_pendiente'])}. "
              f"El Reporte 1 muestra un saldo devengado por pagar de {_bs(t['saldo_por_pagar'])}.")
    concl = "Los saldos devengados sin pago representan obligaciones reconocidas; mantenerlos en el tiempo genera riesgo de reclamos y afecta la imagen de la entidad."
    reco = ["Programar el pago de los devengados pendientes en orden de antigüedad, verificando conformidad y documentación completa.",
            "Revisar los devengados de documentos aún no aprobados (ELABORADO/VERIFICADO) y concluir su aprobación o anularlos.",
            "Emitir un calendario de pagos con Tesorería según disponibilidad por fuente."]
    return {"interpretacion": interp, "conclusion": concl, "recomendacion": reco}


def conciliacion(ind: Indicadores) -> dict:
    c = ind.conciliacion
    if not c:
        return {}
    interp = (f"De {c['r9_docs_pago']} documentos de pago del Reporte 9, {c['r9_docs_pago_con_r10']} ({fmt_pct(c['pct_conciliacion_cantidad'])}) se encuentran en el Reporte 10 "
              f"({fmt_pct(c['pct_conciliacion_monto'])} en importe). Registros de Tesorería sin par en el Reporte 9: {c['r10_sin_cruce']} ({c['r10_sin_cruce_sip']} SIP y {c['r10_sin_cruce_anulado']} anulados).")
    concl = ("La conciliación es " + ("alta" if c["pct_conciliacion_cantidad"] >= 95 else "parcial") + ("; las diferencias corresponden a pagos por otro medio o a registros sin imputación." if c["pct_conciliacion_cantidad"] < 100 else "."))
    reco = ["Investigar los documentos de pago sin registro en Tesorería (posibles cheques u otros medios) y documentar su respaldo.",
            "Revisar los pagos anulados en Tesorería para asegurar que su efecto presupuestario esté revertido.",
            "Repetir esta conciliación cada mes antes del cierre."]
    return {"interpretacion": interp, "conclusion": concl, "recomendacion": reco}
