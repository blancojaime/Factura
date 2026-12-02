"""Redacción dinámica del resumen ejecutivo y de las conclusiones, a partir de los indicadores."""
from __future__ import annotations

from app.reports.indicadores import Indicadores, fecha_larga
from app.utils.numfmt import fmt_bo, fmt_pct


def _bs(x) -> str:
    return "Bs " + fmt_bo(x)


def nivel(p: float) -> str:
    if p >= 90:
        return "muy alto"
    if p >= 70:
        return "alto"
    if p >= 50:
        return "medio"
    if p >= 30:
        return "bajo"
    return "muy bajo"


def resumen_ejecutivo(ind: Indicadores, entidad: dict) -> list[str]:
    t = ind.totales
    nom = entidad.get("nombre") or "la entidad"
    out = []
    out.append(
        f"Al {fecha_larga(ind.fecha_corte)}, {nom} registra un Presupuesto Vigente de {_bs(t['pres_vigente'])} para la gestión {ind.gestion}, "
        f"resultante de un Presupuesto Inicial de {_bs(t['pres_inicial'])} y modificaciones aprobadas netas por {_bs(t['mod_aprobadas'])}.")
    out.append(
        f"La ejecución del gasto alcanza un Devengado de {_bs(t['devengado'])}, equivalente al {fmt_pct(t['pct_dev'])} del Presupuesto Vigente "
        f"(nivel de ejecución {nivel(t['pct_dev'])}). De lo devengado se ha Pagado {_bs(t['pagado'])}, es decir el {fmt_pct(t['pct_pag_dev'])} "
        f"(Pagado respecto al Presupuesto Vigente: {fmt_pct(t['pct_pag_vig'])}).")
    out.append(
        f"Queda un Saldo por Devengar de {_bs(t['saldo_devengar'])} ({fmt_pct(100 - t['pct_dev'])} del Presupuesto Vigente) y un Saldo Devengado por "
        f"Pagar de {_bs(t['saldo_por_pagar'])}. En etapas previas se registran Preventivos por {_bs(t['preventivo'])} "
        f"({fmt_pct(t['pct_prev'])}) y Compromisos por {_bs(t['compromiso'])} ({fmt_pct(t['pct_comp'])}) del Presupuesto Vigente.")
    if len(ind.por_cat):
        top = ind.por_cat.iloc[0]
        out.append(f"La categoría programática de mayor presupuesto es «{top['desc_cat_prg'].strip()}» ({top['cat_prg']}), con {_bs(top['pres_vigente'])} vigentes "
                   f"y una ejecución devengada del {fmt_pct(top['pct_dev'])}.")
    if len(ind.por_fuente):
        f0 = ind.por_fuente.iloc[0]
        out.append(f"Por fuente de financiamiento, {f0['nombre']} concentra el {fmt_pct(100 * f0['pres_vigente'] / t['pres_vigente'] if t['pres_vigente'] else 0)} "
                   f"del Presupuesto Vigente.")
    if ind.sip["registros"]:
        out.append(f"En Tesorería se identifican {ind.sip['registros']} pagos sin imputación presupuestaria (SIP) vigentes por {_bs(ind.sip['monto'])}.")
    c = ind.conciliacion
    if c:
        out.append(f"La conciliación entre el Reporte 9 (Presupuesto) y el Reporte 10 (Tesorería) alcanza el {fmt_pct(c['pct_conciliacion_cantidad'])} de los documentos de pago "
                   f"({fmt_pct(c['pct_conciliacion_monto'])} en importe).")
    return out


def conclusiones(ind: Indicadores) -> list[str]:
    t, c = ind.totales, ind.conciliacion
    out = []
    pc = ind.por_cat
    bajos = pc[(pc["pres_vigente"] > 0) & (pc["pct_dev"] < 30)].sort_values("saldo_devengar", ascending=False)
    if len(bajos):
        b = bajos.iloc[0]
        out.append(f"Existen {len(bajos)} categorías programáticas con ejecución devengada inferior al 30%; la de mayor saldo por devengar es «{b['desc_cat_prg'].strip()}» "
                   f"({b['cat_prg']}) con {_bs(b['saldo_devengar'])}. Se recomienda revisar su programación de contrataciones.")
    sin_mov = pc[(pc["pres_vigente"] > 0) & (pc["devengado"] == 0)]
    if len(sin_mov):
        out.append(f"{len(sin_mov)} categorías programáticas con presupuesto vigente ({_bs(sin_mov['pres_vigente'].sum())}) no registran devengado a la fecha de corte.")
    if t["saldo_por_pagar"] > 0.005 or c.get("devengados_pendientes"):
        txt = f"El saldo devengado pendiente de pago según el Reporte 1 es de {_bs(t['saldo_por_pagar'])}."
        if c.get("devengados_pendientes"):
            txt += f" En el Reporte 9 se identifican {c['devengados_pendientes']} devengados con saldo por pagar de {_bs(c['monto_devengado_pendiente'])}"
            e = (ind.explic or {}).get("devengado")
            if e and e["no_aprobados"]:
                txt += f", que incluyen {_bs(e['no_aprobados'])} de documentos aún no aprobados (ELABORADO/VERIFICADO)"
            txt += "."
        out.append(txt)
    if c and c.get("r9_docs_pago_sin_r10"):
        out.append(f"{c['r9_docs_pago_sin_r10']} documentos de pago (Bs {fmt_bo(c['monto_pago_sin_r10'])}) no se encuentran en el Reporte 10 de transferencias electrónicas; "
                   "corresponde verificar si fueron pagados por otro medio (cheque) o si requieren regularización.")
    if ind.sip["registros"]:
        out.append("Los pagos SIP deben regularizarse presupuestariamente conforme a la normativa vigente; se sugiere verificar su respaldo y su imputación.")
    out.extend(a for a in ind.alertas if "no figuran en el Reporte 10" not in a)     # ya comentado arriba
    if not out:
        out.append("No se identificaron observaciones relevantes con los datos procesados.")
    return out
