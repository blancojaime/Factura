"""Tablas derivadas adicionales (v1.5): planillas de sueldos (Reporte 10, Tipo «Planilla») y preventivos/compromisos por apertura programática (Reporte 9)."""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

from app.reports.indicadores import MESES

MES_NUM = {m: i + 1 for i, m in enumerate(MESES)}
_MES_RE = re.compile(r"\b(" + "|".join(MESES) + r")\b\s*(?:de|del|/|-)?\s*(\d{4})?", re.I)
NO_APROBADOS = ("ELABORADO", "VERIFICADO")


def etiqueta_mes(per: str | None) -> str:
    """'2026-03' -> 'Marzo 2026'."""
    if not per or not isinstance(per, str) or "-" not in per:
        return ""
    a, m = per.split("-")
    return f"{MESES[int(m) - 1].capitalize()} {a}"


def mes_de_glosa(glosa, fecha_pago) -> tuple[str | None, str]:
    """Mes al que corresponde la planilla: el que menciona la glosa («SUELDOS MES DE MAYO/2026»); si no lo dice, el de la fecha de pago."""
    fp = pd.Timestamp(fecha_pago) if pd.notna(fecha_pago) else None
    if isinstance(glosa, str):
        m = _MES_RE.search(glosa.lower())
        if m:
            mes = MES_NUM[m.group(1).lower()]
            anio = int(m.group(2)) if m.group(2) else (fp.year if fp is not None else None)
            if anio:
                return f"{anio}-{mes:02d}", "glosa"
    if fp is not None:
        return f"{fp.year}-{fp.month:02d}", "fecha de pago"
    return None, "sin fecha"


def planillas_df(r10: pd.DataFrame | None, r8: pd.DataFrame | None = None) -> pd.DataFrame:
    """Pagos del Reporte 10 de tipo «Planilla» (comprobante de planilla, sin clave C-31 de 6 partes), sin los anulados.
    total aprobado = Total Autorizado · líquido pagado = Total Líquido · retenido = aprobado − líquido."""
    cols = ["beneficiario", "documento", "nro_pago", "nro_cbte", "fecha_pago", "mes_pago", "mes_planilla", "mes_origen", "glosa", "estado",
            "total_autorizado", "retenido", "liquido", "nro_cheque", "ck_estado", "ck_fecha_entregado", "ck_fecha_conciliacion"]
    if r10 is None or len(r10) == 0 or "tipo_cbte" not in r10:
        return pd.DataFrame(columns=cols)
    x = r10[(r10["tipo_cbte"] == "PLANILLA") & ~r10["estado"].fillna("").str.startswith("ANULADO")].copy()
    if x.empty:
        return pd.DataFrame(columns=cols)
    x["fecha_pago"] = pd.to_datetime(x["fecha_gen_pago"], errors="coerce")
    x["mes_pago"] = x["fecha_pago"].map(lambda d: f"{d.year}-{d.month:02d}" if pd.notna(d) else None)
    mm = [mes_de_glosa(g, f) for g, f in zip(x["glosa"], x["fecha_pago"])]
    x["mes_planilla"] = [a for a, _ in mm]
    x["mes_origen"] = [b for _, b in mm]
    x["total_autorizado"] = x["total_autorizado"].fillna(0.0).astype(float)
    x["liquido"] = x["total_liquido"].fillna(0.0).astype(float)
    x["retenido"] = (x["total_autorizado"] - x["liquido"]).round(2)
    x["beneficiario"] = x["beneficiario"].fillna("(sin nombre)").astype(str).str.strip()
    x["nro_cbte"] = x["nro_cbte_norm"] if "nro_cbte_norm" in x else x["nro_cbte"]
    for c in ("nro_cheque", "ck_estado", "ck_fecha_entregado", "ck_fecha_conciliacion"):
        x[c] = None
    if r8 is not None and len(r8) and (r8["grupo"] == "PLA").any():           # Reporte 8, grupo PLA: se relaciona por Nro. Pago (cheque vigente, no anulado)
        p = r8[(r8["grupo"] == "PLA") & r8["nro_pago"].notna()].copy()
        p = p.sort_values("estado", key=lambda s_: s_.fillna("").str.startswith("ANULADO"))          # el cheque vigente pesa más que el anulado
        norm = lambda v: v.astype(str).str.strip().str.lstrip("0")                                   # noqa: E731
        p["_k"] = norm(p["nro_pago"]) + "|" + norm(p["documento"].fillna(""))
        p1 = p.drop_duplicates("_k").set_index("_k")
        p2 = p.drop_duplicates("nro_pago", keep=False)                                               # Nro. Pago único en el R8 (respaldo si el documento no coincide)
        p2 = p2.assign(_k2=norm(p2["nro_pago"])).set_index("_k2")
        k1 = norm(x["nro_pago"]) + "|" + norm(x["documento"].fillna("")); k2 = norm(x["nro_pago"])
        for dst, src in (("nro_cheque", "nro_cheque"), ("ck_estado", "estado"), ("ck_fecha_entregado", "fecha_entregado"), ("ck_fecha_conciliacion", "fecha_conciliacion")):
            d1, d2 = p1[src].to_dict(), p2[src].to_dict()
            vals = [d1.get(a) if pd.notna(d1.get(a)) else d2.get(b) for a, b in zip(k1, k2)]
            x[dst] = pd.to_datetime(pd.Series(vals, index=x.index), errors="coerce") if "fecha" in dst else pd.Series(vals, index=x.index, dtype=object)
    x = x[cols].sort_values(["beneficiario", "mes_planilla", "fecha_pago"], na_position="last").reset_index(drop=True)
    return x


def prev_comp_df(integral: pd.DataFrame | None) -> pd.DataFrame:
    """Preventivos y compromisos por apertura programática (a partir del Reporte 9).
    Se agrupa por Nº de preventivo y categoría programática (la cadena Preventivo → Compromiso → Devengado → Pago de un mismo C-31 base).
    Saldo por Comprometer = Preventivo − Comprometido · Saldo por Devengar = (Comprometido, o el Preventivo si aún no se comprometió) − Devengado ·
    Saldo por Pagar = Devengado − Pagado. Se excluyen los documentos ELABORADO/VERIFICADO (el Reporte 1 tampoco los computa)."""
    cols = ["cat_prg", "desc_cat_prg", "fecha_registro", "clave_c31", "glosa", "preventivo", "comprometido", "devengado", "pagado",
            "saldo_comprometer", "saldo_devengar", "saldo_pagar", "situacion"]
    if integral is None or len(integral) == 0:
        return pd.DataFrame(columns=cols)
    x = integral[(integral["origen_registro"] != "R10 (sin R9)") & integral["n_prev"].notna() & integral["cat_prg"].notna()].copy()
    x = x[~x["estado_doc"].isin(NO_APROBADOS)]
    if x.empty:
        return pd.DataFrame(columns=cols)
    x["_f"] = x["fecha_aprobacion"].where(x["fecha_aprobacion"].notna(), x["fecha_firma"])
    x["_es_prev"] = (x["n_com"].fillna(0) == 0) & (x["n_dev"].fillna(0) == 0) & (x["n_pag"].fillna(0) == 0) & (x["tipo_mov"] == "Original")
    rows = []
    for (np_, cat), g in x.groupby(["n_prev", "cat_prg"], sort=False):
        pre = g[g["_es_prev"]]
        ref = pre.iloc[0] if len(pre) else g.iloc[0]
        prev, comp = float(g["imp_preventivo"].fillna(0).sum()), float(g["imp_compromiso"].fillna(0).sum())
        dev, pag = float(g["imp_devengado"].fillna(0).sum()), float(g["imp_pago"].fillna(0).sum())
        if abs(prev) < 0.005 and abs(comp) < 0.005:
            continue
        f = ref["_f"] if pd.notna(ref["_f"]) else g["_f"].min()
        base = comp if abs(comp) > 0.005 else prev
        sd = round(base - dev, 2)
        if abs(sd) < 0.005 and abs(dev - pag) < 0.005:
            sit = "PAGADO"
        elif abs(sd) < 0.005:
            sit = "DEVENGADO · SALDO POR PAGAR"
        elif dev > 0.005:
            sit = "DEVENGADO PARCIAL"
        elif abs(comp) > 0.005:
            sit = "COMPROMETIDO · POR DEVENGAR"
        else:
            sit = "PREVENTIVO · POR COMPROMETER"
        rows.append(dict(cat_prg=cat, desc_cat_prg=ref.get("desc_cat_prg"), fecha_registro=f, clave_c31=ref["clave_c31"],
                         glosa=ref.get("resumen") if isinstance(ref.get("resumen"), str) else None, preventivo=round(prev, 2), comprometido=round(comp, 2),
                         devengado=round(dev, 2), pagado=round(pag, 2), saldo_comprometer=round(prev - comp, 2), saldo_devengar=sd,
                         saldo_pagar=round(dev - pag, 2), situacion=sit))
    out = pd.DataFrame(rows, columns=cols)
    return out.sort_values(["cat_prg", "fecha_registro", "clave_c31"], na_position="last").reset_index(drop=True)


def planillas_resumen(pl: pd.DataFrame) -> dict:
    """Agregados para el informe de planillas."""
    if pl.empty:
        return {}
    per = sorted(p for p in pl["mes_planilla"].dropna().unique())
    por_mes = pl.groupby("mes_planilla").agg(empleados=("beneficiario", "nunique"), pagos=("beneficiario", "count"), aprobado=("total_autorizado", "sum"),
                                              retenido=("retenido", "sum"), liquido=("liquido", "sum")).reindex(per).reset_index()
    por_mes["retencion_pct"] = np.where(por_mes["aprobado"] != 0, por_mes["retenido"] / por_mes["aprobado"] * 100, 0.0)
    por_mes["promedio"] = np.where(por_mes["empleados"] > 0, por_mes["liquido"] / por_mes["empleados"], 0.0)
    por_mes["var_liquido"] = por_mes["liquido"].diff()
    mat = pl.pivot_table(index="beneficiario", columns="mes_planilla", values="liquido", aggfunc="sum").reindex(columns=per)
    mat["total"] = mat[per].sum(axis=1)
    mat["meses_pagados"] = mat[per].notna().sum(axis=1)
    mat = mat.sort_values(["meses_pagados", "total"], ascending=[True, False])
    por_benef = pl.groupby("beneficiario").agg(pagos=("liquido", "count"), aprobado=("total_autorizado", "sum"), retenido=("retenido", "sum"),
                                               liquido=("liquido", "sum")).sort_values("liquido", ascending=False).reset_index()
    por_estado = pl.groupby(["mes_planilla", "estado"]).agg(pagos=("liquido", "count"), liquido=("liquido", "sum")).reset_index()
    return dict(periodos=per, por_mes=por_mes, matriz=mat, por_benef=por_benef, por_estado=por_estado)


def deuda_personal(integral: pd.DataFrame | None) -> pd.DataFrame:
    """Servicios personales (grupo de gasto 1) según el Reporte 9: devengado vs. pagado por mes de aprobación. Un devengado sin pago equivalente
    en el mismo mes indica posible deuda de sueldos pendiente de pago."""
    cols = ["mes", "devengado", "pagado", "saldo"]
    if integral is None or len(integral) == 0:
        return pd.DataFrame(columns=cols)
    x = integral[(integral["origen_registro"] != "R10 (sin R9)") & (integral["grupo_gasto"] == "1") & ~integral["estado_doc"].isin(NO_APROBADOS)].copy()
    if x.empty:
        return pd.DataFrame(columns=cols)
    x["_f"] = x["fecha_aprobacion"].where(x["fecha_aprobacion"].notna(), x["fecha_firma"])
    x = x[x["_f"].notna()]
    x["mes"] = x["_f"].map(lambda d: f"{d.year}-{d.month:02d}")
    g = x.groupby("mes").agg(devengado=("imp_devengado", "sum"), pagado=("imp_pago", "sum")).reset_index()
    g["saldo"] = (g["devengado"] - g["pagado"]).round(2)
    return g.sort_values("mes").reset_index(drop=True)
