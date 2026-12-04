"""Cálculo de indicadores de ejecución presupuestaria y financiera a la fecha de corte."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from app.config import GRUPOS_GASTO
from app.utils.numfmt import fmt_bo

SUMCOLS = ["pres_inicial", "mod_aprobadas", "pres_vigente", "preventivo", "compromiso", "devengado", "pagado"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def fecha_larga(d) -> str:
    d = pd.Timestamp(d)
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def ritmo_anual(fecha_corte, gestion: int) -> float:
    """% del año fiscal transcurrido a la fecha de corte: referencia de ejecución lineal (12 meses iguales)."""
    f = pd.Timestamp(fecha_corte)
    if f.year != int(gestion):
        return 100.0 if f.year > int(gestion) else 0.0
    dias = 366 if f.is_leap_year else 365
    return round(f.dayofyear / dias * 100.0, 2)


def pct(a, b) -> float:
    return float(a) / float(b) * 100.0 if b else 0.0


def _agg(df: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    g = df.groupby(by, dropna=False)[SUMCOLS].sum().reset_index()
    g["saldo_devengar"] = g["pres_vigente"] - g["devengado"]
    g["saldo_por_pagar"] = g["devengado"] - g["pagado"]
    g["pct_dev"] = np.where(g["pres_vigente"] != 0, g["devengado"] / g["pres_vigente"] * 100, 0.0)
    g["pct_pag_dev"] = np.where(g["devengado"] != 0, g["pagado"] / g["devengado"] * 100, 0.0)
    g["pct_pag_vig"] = np.where(g["pres_vigente"] != 0, g["pagado"] / g["pres_vigente"] * 100, 0.0)
    return g


@dataclass
class Indicadores:
    fecha_corte: pd.Timestamp
    gestion: int
    totales: dict
    por_cat: pd.DataFrame
    por_fuente: pd.DataFrame
    por_fuente_org: pd.DataFrame
    por_grupo: pd.DataFrame
    por_partida: pd.DataFrame
    cat_partida: pd.DataFrame
    por_programa: pd.DataFrame
    cat_fte_org: pd.DataFrame
    detalle: pd.DataFrame
    por_libreta: pd.DataFrame
    sip: dict
    pendientes: pd.DataFrame
    conciliacion: dict
    r9_totales: dict = field(default_factory=dict)
    alertas: list[str] = field(default_factory=list)
    explic: dict | None = None
    ritmo: float = 0.0            # % del año transcurrido a la fecha de corte (ejecución lineal esperada)
    planillas: pd.DataFrame = field(default_factory=pd.DataFrame)       # R10 tipo «Planilla» (sin anulados)
    prev_comp: pd.DataFrame = field(default_factory=pd.DataFrame)       # preventivos y compromisos por apertura programática (R9)
    deuda_personal: pd.DataFrame = field(default_factory=pd.DataFrame)  # servicios personales: devengado vs pagado por mes (R9)
    cheques: pd.DataFrame | None = None                                 # tabla plana del Reporte 8 (si se cargó)


def calcular(ej: pd.DataFrame, cruce, fecha_corte, gestion: int, cat_fte: dict | None = None, cat_org: dict | None = None,
             r9_det: pd.DataFrame | None = None, explic: dict | None = None) -> Indicadores:
    cat_fte, cat_org = cat_fte or {}, cat_org or {}
    t = {c: float(ej[c].sum()) for c in SUMCOLS}
    t["saldo_devengar"] = t["pres_vigente"] - t["devengado"]
    t["saldo_por_pagar"] = t["devengado"] - t["pagado"]
    t["pct_dev"] = pct(t["devengado"], t["pres_vigente"])
    t["pct_pag_dev"] = pct(t["pagado"], t["devengado"])
    t["pct_pag_vig"] = pct(t["pagado"], t["pres_vigente"])
    t["pct_comp"] = pct(t["compromiso"], t["pres_vigente"])
    t["pct_prev"] = pct(t["preventivo"], t["pres_vigente"])

    desc = ej.drop_duplicates("cat_prg").set_index("cat_prg")["desc_cat_prg"].to_dict() if "desc_cat_prg" in ej else {}
    por_cat = _agg(ej, ["cat_prg"])
    por_cat.insert(1, "desc_cat_prg", por_cat["cat_prg"].map(desc).fillna("(sin descripción en Reporte 7)"))
    por_cat = por_cat.sort_values("pres_vigente", ascending=False).reset_index(drop=True)

    pf = _agg(ej, ["fte"])
    pf.insert(1, "nombre", pf["fte"].map(lambda x: cat_fte.get(x, f"Fuente {x}")))
    pf = pf.sort_values("pres_vigente", ascending=False).reset_index(drop=True)
    pfo = _agg(ej, ["fte", "org"])
    pfo.insert(2, "nombre", [f"{cat_fte.get(f, 'Fte. ' + f)} / {cat_org.get(o, 'Org. ' + o)}" for f, o in zip(pfo["fte"], pfo["org"])])
    pfo = pfo.sort_values("pres_vigente", ascending=False).reset_index(drop=True)

    pg = _agg(ej, ["grupo_gasto"])
    pg.insert(1, "nombre", pg["grupo_gasto"].map(lambda x: GRUPOS_GASTO.get(str(x), "Sin clasificar")))
    pg["grupo_gasto"] = pg["grupo_gasto"].astype(str)
    pg = pg.sort_values("grupo_gasto").reset_index(drop=True)

    pp = _agg(ej, ["objeto"])
    dobj = ej.dropna(subset=["desc_objeto"]).drop_duplicates("objeto").set_index("objeto")["desc_objeto"].to_dict() if "desc_objeto" in ej else {}
    pp.insert(1, "desc_objeto", pp["objeto"].map(dobj).fillna(""))
    pp = pp.sort_values("pres_vigente", ascending=False).reset_index(drop=True)

    if "programa" in ej.columns:
        pgm = _agg(ej, ["programa"])
        dp = ej.dropna(subset=["desc_programa"]).drop_duplicates("programa").set_index("programa")["desc_programa"].to_dict() if "desc_programa" in ej else {}
        pgm.insert(1, "desc_programa", pgm["programa"].map(dp).fillna("(sin denominación: impórtela en Configuración)"))
        pgm = pgm.sort_values("programa").reset_index(drop=True)
    else:
        pgm = pd.DataFrame()
    plb = pd.DataFrame()
    if cruce is not None and "libreta" in cruce.integral.columns:
        ig = cruce.integral
        ig = ig[(ig["imp_pago"].fillna(0) != 0) & ig["libreta"].notna()]
        if len(ig):
            plb = ig.groupby(["libreta"], dropna=False).agg(
                denominacion=("libreta_descripcion", lambda x: next((v for v in x if isinstance(v, str) and v), "(sin denominación: impórtela en Configuración)")),
                cuenta=("cuenta", "first"), banco=("banco", "first"), documentos=("clave_c31", "nunique"), pagado=("imp_pago", "sum")).reset_index()
            plb = plb.sort_values("pagado", ascending=False).reset_index(drop=True)

    cfo = _agg(ej, ["cat_prg", "fte", "org"])
    cfo.insert(1, "desc_cat_prg", cfo["cat_prg"].map(desc).fillna(""))
    dfte = ej.dropna(subset=["desc_fte"]).drop_duplicates("fte").set_index("fte")["desc_fte"].to_dict() if "desc_fte" in ej else {}
    dorg = ej.dropna(subset=["desc_org"]).drop_duplicates("org").set_index("org")["desc_org"].to_dict() if "desc_org" in ej else {}
    cfo.insert(4, "desc_fte", cfo["fte"].map(dfte).fillna(cfo["fte"].map(lambda x: cat_fte.get(x, ""))))
    cfo.insert(6, "desc_org", cfo["org"].map(dorg).fillna(cfo["org"].map(lambda x: cat_org.get(x, ""))))
    cfo = cfo.sort_values(["cat_prg", "fte", "org"]).reset_index(drop=True)

    det_rep = pd.DataFrame()
    if cruce is not None:
        ig = cruce.integral
        x = ig[(ig["origen_registro"] != "R10 (sin R9)") & ((ig["imp_pago"].fillna(0) != 0) | (ig["imp_devengado"].fillna(0) != 0))].copy()
        sip = ig[ig["origen_registro"] == "R10 (sin R9)"].copy()
        if len(sip):
            sip["prg"] = "SIP"; sip["cat_prg"] = "SIN IMPUTACIÓN"; sip["imp_pago"] = sip["tes_total_liquido"]; sip["imp_devengado"] = 0.0
            sip["fecha_aprobacion"] = sip["tes_fecha_pago"]
            x = pd.concat([x, sip[~sip["tes_estado"].fillna("").str.startswith("ANULADO")]], ignore_index=True)
        x["fecha"] = x["tes_fecha_pago"].where(x["tes_fecha_pago"].notna(), x["fecha_aprobacion"])
        x["glosa"] = x["resumen"].where(x["resumen"].notna(), x["tes_glosa"])
        x["prg"] = x["prg"].fillna("—")
        det_rep = x.sort_values(["prg", "cat_prg", "objeto", "fecha"], na_position="last").reset_index(drop=True)

    cp = _agg(ej, ["cat_prg", "objeto"])
    cp.insert(1, "desc_cat_prg", cp["cat_prg"].map(desc).fillna(""))
    cp.insert(3, "desc_objeto", cp["objeto"].map(dobj).fillna(""))

    sip: dict = {"registros": 0, "monto": 0.0, "anulados": 0, "monto_anulado": 0.0, "por_estado": pd.DataFrame(), "top": pd.DataFrame(), "detalle": pd.DataFrame()}
    pend = pd.DataFrame()
    conc: dict = {}
    alertas: list[str] = []
    if cruce is not None:
        r = cruce.cruce_r10
        s = r[r["es_sip"].astype(bool)].copy()
        vig = s[~s["estado"].fillna("").str.startswith("ANULADO")]
        sip.update(registros=len(vig), monto=float(vig["total_liquido"].sum()), monto_autorizado=float(vig["total_autorizado"].sum()),
                   anulados=len(s) - len(vig), monto_anulado=float(s.loc[~s.index.isin(vig.index), "total_autorizado"].sum()), detalle=s)
        if len(vig):
            sip["por_estado"] = vig.groupby("estado").agg(registros=("nro_pago", "count"), monto=("total_liquido", "sum")).reset_index()
            sip["top"] = (vig.groupby("beneficiario").agg(registros=("nro_pago", "count"), monto=("total_liquido", "sum"))
                          .sort_values("monto", ascending=False).head(10).reset_index())
            sip["glosas"] = vig.groupby("glosa").agg(monto=("total_liquido", "sum")).sort_values("monto", ascending=False).head(5).reset_index()
        pend = cruce.pendientes
        conc = dict(cruce.stats)
        if conc.get("r9_docs_pago_sin_r10"):
            alertas.append(f"{conc['r9_docs_pago_sin_r10']} documentos de pago del Reporte 9 (Bs {fmt_bo(conc['monto_pago_sin_r10'])}) no figuran en el Reporte 10.")
    r9t = {}
    if r9_det is not None and len(r9_det):
        r9t = {c: float(r9_det[c].sum()) for c in ("imp_preventivo", "imp_compromiso", "imp_devengado", "imp_pago")}
        dif = r9t["imp_devengado"] - t["devengado"]
        if abs(dif) > 0.01:
            e = (explic or {}).get("devengado")
            if e and abs(e["sin_explicar"]) <= 0.01:
                alertas.append(f"El devengado del Reporte 9 excede al del Reporte 1 en Bs {fmt_bo(dif)}; la diferencia queda totalmente explicada por "
                               f"{explic['docs_no_aprobados']} documento(s) aún no aprobado(s) (estados ELABORADO/VERIFICADO), que el Reporte 1 no computa.")
            else:
                alertas.append(f"El devengado del Reporte 9 (Bs {fmt_bo(r9t['imp_devengado'])}) difiere del Reporte 1 (Bs {fmt_bo(t['devengado'])}) en Bs {fmt_bo(dif)}"
                               + (f", de los cuales Bs {fmt_bo(e['sin_explicar'])} no se explican por documentos no aprobados." if e else "."))
        if abs(r9t["imp_pago"] - t["pagado"]) > 0.01:
            alertas.append(f"El pagado del Reporte 9 difiere del Reporte 1 en Bs {fmt_bo(r9t['imp_pago'] - t['pagado'])}.")
    from app.reports import extras
    ind = Indicadores(pd.Timestamp(fecha_corte), int(gestion), t, por_cat, pf, pfo, pg, pp, cp, pgm, cfo, det_rep, plb, sip, pend, conc, r9t, alertas, explic, ritmo_anual(fecha_corte, gestion))
    if cruce is not None:
        ind.planillas = extras.planillas_df(cruce.cruce_r10, getattr(cruce, "cheques", None))
        ind.prev_comp = extras.prev_comp_df(cruce.integral)
        ind.deuda_personal = extras.deuda_personal(cruce.integral)
        ind.cheques = getattr(cruce, "cheques", None)
        if ind.cheques is not None and conc.get("r8_ega_sin_relacion"):
            alertas.append(f"{conc['r8_ega_sin_relacion']} cheque(s) EGA del Reporte 8 no tienen un C-31 equivalente en el Reporte 9.")
        if ind.cheques is not None and conc.get("r8_sin_conciliar"):
            alertas.append(f"{conc['r8_sin_conciliar']} cheque(s) EGA del Reporte 8 aún no tienen fecha de conciliación bancaria.")
    return ind
