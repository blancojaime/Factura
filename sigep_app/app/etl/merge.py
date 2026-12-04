"""Motor de relaciones entre reportes.

  * R1 + R7  : se inyecta la 'Descripción Programática' (R7) en todos los registros del R1 por Cat. Prog. normalizada
               (sin perder filas: left join) y se concilian los totales por categoría.
  * R9 + R10 : clave única C-31 'Nº Prev.Nº Com.Nº Dev.Nº Pag.Nº Sec.Nº SIP' del R9 contra 'Nro. Cbte.' del R10.
               Respaldo: 'Nº de Pago' (R9) = 'Nro. Pago' (R10), necesario para los comprobantes de planilla (132.0),
               que no traen el C-31 completo. Resultado: tabla plana integral con tesorería y libretas.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from app.etl.keys import grupo_gasto, norm_id

AMOUNTS = ["pres_inicial", "mod_aprobadas", "pres_vigente", "preventivo", "compromiso", "devengado", "pagado"]


# ------------------------------------------------------------------ R1 + R7
@dataclass
class Ejecucion:
    df: pd.DataFrame
    stats: dict = field(default_factory=dict)
    control: pd.DataFrame | None = None


def consolidar_ejecucion(r1: pd.DataFrame, r7: pd.DataFrame | None, programas: dict | None = None,
                         fuentes: dict | None = None, organismos: dict | None = None) -> Ejecucion:
    df = r1.copy()
    stats = {"registros_r1": len(df)}
    if r7 is not None and len(r7):
        cat = r7.drop_duplicates("cat_prg")[["cat_prg", "desc_cat_prg"]]
        df = df.merge(cat, on="cat_prg", how="left", validate="m:1")
        sin = df["desc_cat_prg"].isna()
        stats["filas_sin_descripcion"] = int(sin.sum())
        stats["cat_prg_sin_descripcion"] = sorted(df.loc[sin, "cat_prg"].unique().tolist())
        assert len(df) == len(r1), "El cruce R1-R7 no debe alterar la cantidad de filas"
        # control de totales por categoría: Σ R1 vs R7 (solo sobre los importes que el R7 trae)
        cols = [c for c in ("pres_vigente", "devengado", "pagado") if c in r7.columns]
        if cols:
            a = r1.groupby("cat_prg")[cols].sum()
            b = r7.drop_duplicates("cat_prg").set_index("cat_prg")[cols]
            ctl = a.join(b, how="outer", lsuffix="_r1", rsuffix="_r7").fillna(0.0)
            for c in cols:
                ctl[f"dif_{c}"] = (ctl[f"{c}_r1"] - ctl[f"{c}_r7"]).round(2)
            ctl = ctl.reset_index()
            ctl["coincide"] = (ctl[[f"dif_{c}" for c in cols]].abs() <= 0.01).all(axis=1)
            stats["categorias_con_diferencia_r1_r7"] = int((~ctl["coincide"]).sum())
            stats["control_total_dif"] = {c: round(float(ctl[f"dif_{c}"].sum()), 2) for c in cols}
        else:
            ctl = None
    else:
        df["desc_cat_prg"] = None
        ctl = None
    df["grupo_gasto"] = df["objeto"].map(grupo_gasto)
    # programa presupuestario = primeros 3 dígitos de la categoría programática (000.0.001 -> 000), con su denominación del catálogo
    # Categoría programática = PRG . PRY . ACT  (programa, proyecto, actividad) -> columnas propias
    partes = df["cat_prg"].str.split(".", expand=True)
    df["prg"], df["pry"], df["act"] = partes[0], partes[1], partes[2]
    df["programa"] = df["prg"]
    df["desc_programa"] = df["programa"].map(programas or {})
    df["desc_fte"] = df["fte"].map(fuentes or {})
    df["desc_org"] = df["org"].map(organismos or {})
    if programas:
        sin = sorted(df.loc[df["desc_programa"].isna(), "programa"].unique().tolist())
        stats["programas_sin_denominacion"] = sin
    return Ejecucion(df, stats, ctl)


# ------------------------------------------------------------------ R9 + R10
@dataclass
class Cruce:
    integral: pd.DataFrame            # tabla plana integral Presupuesto-Tesorería
    cruce_r10: pd.DataFrame           # una fila por registro R10 con su resultado de cruce
    pendientes: pd.DataFrame          # devengados con saldo pendiente de pago
    stats: dict = field(default_factory=dict)
    cheques: pd.DataFrame | None = None   # tabla plana del Reporte 8 (cheques) con su relación con el gasto


def _digits(x) -> str:
    return re.sub(r"\D", "", str(x)) if x is not None and not (isinstance(x, float) and np.isnan(x)) else ""


def construir_cruce(docs: pd.DataFrame, det: pd.DataFrame, r10: pd.DataFrame, libretas: pd.DataFrame | None = None,
                    r7: pd.DataFrame | None = None, r1: pd.DataFrame | None = None, tol: float = 0.01,
                    programas: dict | None = None, fuentes: dict | None = None, organismos: dict | None = None,
                    r8: pd.DataFrame | None = None) -> Cruce:
    docs = docs.copy()
    r10 = r10.reset_index(drop=True).copy()
    docs["nro_pago_n"] = docs["nro_pago"].map(norm_id)
    r10["nro_pago_n"] = r10["nro_pago"].map(norm_id)

    # ---- 1) cruce: C-31 exacto, respaldo por Nro. Pago ----
    by_clave = dict(zip(docs["clave_c31"], docs["doc_seq"]))
    orig = docs[docs["nro_pago_n"].notna()].sort_values(["tipo_mov"], key=lambda s: (s != "Original"))   # Originales primero
    by_pago = {}
    for seq, np_ in zip(orig["doc_seq"], orig["nro_pago_n"]):
        by_pago.setdefault(np_, seq)
    rows = []
    for i, r in r10.iterrows():
        seq, metodo, motivo = None, "SIN_CRUCE", None
        if isinstance(r["clave_c31"], str) and r["clave_c31"] in by_clave:
            seq, metodo = by_clave[r["clave_c31"]], "C31"
        elif r["nro_pago_n"] in by_pago:
            seq, metodo = by_pago[r["nro_pago_n"]], "NRO_PAGO"
        if seq is None:
            if bool(r["es_sip"]):
                motivo = "SIP: gasto sin imputación presupuestaria (no figura en el Reporte 9)"
            elif str(r["estado"]).startswith("ANULADO"):
                motivo = "Pago anulado en Tesorería (sin documento de pago vigente en R9)"
            else:
                motivo = "Sin documento de pago equivalente en el Reporte 9"
        rows.append(dict(r10_idx=i, doc_seq=seq, metodo=metodo, motivo=motivo))
    cz = pd.DataFrame(rows)
    cz = cz.merge(docs[["doc_seq", "total_autorizado"]].rename(columns={"total_autorizado": "_ta9"}), on="doc_seq", how="left")
    # varios pagos del R10 pueden corresponder a un mismo documento (planilla: un pago por empleado): se compara la SUMA con el total del R9
    suma10 = cz.assign(_t=cz["r10_idx"].map(r10["total_autorizado"])).groupby("doc_seq")["_t"].sum()
    cz["dif_monto"] = (cz["doc_seq"].map(suma10) - cz["_ta9"]).round(2)
    cz = cz.drop(columns="_ta9")
    r10c = pd.concat([r10, cz.drop(columns="r10_idx")], axis=1)

    # ---- 2) estado de pago de cada devengado (grupo Prev-Com-Dev) ----
    d = det.merge(docs[["doc_seq", "n_prev", "n_com", "n_dev", "n_pag", "sist", "tipo_mov", "nro_doc", "resumen"]], on="doc_seq", how="left")
    g = d[d["n_dev"] > 0].groupby(["n_prev", "n_com", "n_dev"]).agg(
        devengado=("imp_devengado", "sum"), pagado=("imp_pago", "sum"), nro_doc=("nro_doc", "first"),
        cat_prg=("cat_prg", "first"), fte=("fte", "first"), org=("org", "first"), objeto=("objeto", "first"),
        resumen=("resumen", "first")).reset_index()
    g["saldo_pendiente"] = (g["devengado"] - g["pagado"]).round(2)
    pend = g[g["saldo_pendiente"] > tol].sort_values("saldo_pendiente", ascending=False).reset_index(drop=True)
    pend.insert(0, "clave_base", pend[["n_prev", "n_com", "n_dev"]].astype(str).agg(".".join, axis=1))
    g["estado_pago"] = np.where(g["saldo_pendiente"] > tol, np.where(g["pagado"] > tol, "PAGO PARCIAL", "PENDIENTE DE PAGO"), "PAGADO")
    est_pago = {(a, b, c): e for a, b, c, e in zip(g["n_prev"], g["n_com"], g["n_dev"], g["estado_pago"])}

    # ---- 3) tabla integral (una fila por línea R9) + R10 ----
    base = det.merge(docs.drop(columns=["nro_pago_n"]), on=["doc_seq", "clave_c31"], how="left", suffixes=("", "_doc"))
    tes_all = r10c[r10c["doc_seq"].notna()]
    tes = tes_all.drop_duplicates("doc_seq").copy()
    multi = tes_all.groupby("doc_seq").size()
    multi = multi[multi > 1]
    if len(multi):                                           # pago colectivo (planilla): una fila por documento con los totales y «VARIOS»
        sm = tes_all[tes_all["doc_seq"].isin(multi.index)].groupby("doc_seq").agg(
            _ta=("total_autorizado", "sum"), _tl=("total_liquido", "sum"), _n=("beneficiario", "nunique"))
        m = tes["doc_seq"].isin(multi.index)
        tes.loc[m, "total_autorizado"] = tes.loc[m, "doc_seq"].map(sm["_ta"])
        tes.loc[m, "total_liquido"] = tes.loc[m, "doc_seq"].map(sm["_tl"])
        tes.loc[m, "beneficiario"] = tes.loc[m, "doc_seq"].map(lambda q: f"VARIOS BENEFICIARIOS ({int(sm.loc[q, '_n'])}) · PAGO COLECTIVO / PLANILLA")
        tes.loc[m, "documento"] = None
        tes.loc[m, "cta_acreditar"] = None
    tes = tes.rename(columns={
        "nro_cbte_norm": "tes_nro_cbte", "nro_pago": "tes_nro_pago", "correlativo": "tes_correlativo", "tipo_doc_id": "tes_tipo_doc_id",
        "documento": "tes_documento", "beneficiario": "tes_beneficiario", "cta_acreditar": "tes_cta_acreditar", "cod_banco": "tes_cod_banco",
        "cuenta_origen": "tes_cuenta_origen", "fecha_gen_pago": "tes_fecha_pago", "fecha_confirmacion": "tes_fecha_confirmacion",
        "estado": "tes_estado", "total_liquido": "tes_total_liquido", "total_autorizado": "tes_total_autorizado",
        "metodo": "cruce_metodo", "dif_monto": "dif_monto_vs_r9", "glosa": "tes_glosa", "formulario": "tes_formulario"})
    keep = ["doc_seq", "cruce_metodo", "tes_nro_cbte", "tes_formulario", "tes_nro_pago", "tes_correlativo", "tes_beneficiario", "tes_tipo_doc_id",
            "tes_documento", "tes_cta_acreditar", "tes_cod_banco", "tes_cuenta_origen", "tes_fecha_pago", "tes_fecha_confirmacion", "tes_estado",
            "tes_total_autorizado", "tes_total_liquido", "dif_monto_vs_r9", "tes_glosa"]
    base = base.merge(tes[keep], on="doc_seq", how="left")
    base["origen_registro"] = np.where(base["cruce_metodo"].notna(), "R9 + R10",
                                       np.where(base["sist"].eq("PAG"), "R9 (pago sin R10)", "R9"))

    def estado(r):
        if r["origen_registro"] == "R9 + R10":
            return "CONCILIADO R9-R10"
        if r["sist"] == "PAG":
            return "PAGO SIN REGISTRO EN R10 (posible cheque u otro medio)"
        if r["n_dev"] > 0:
            return est_pago.get((r["n_prev"], r["n_com"], r["n_dev"]), "")
        return "SIN DEVENGAR"
    base["estado_conciliacion"] = base.apply(estado, axis=1)

    # filas solo de tesorería (R10 sin R9): SIP, anulados, sin cruce
    solo = r10c[r10c["doc_seq"].isna()].copy()
    if len(solo):
        add = pd.DataFrame({
            "origen_registro": "R10 (sin R9)", "clave_c31": solo["clave_c31"], "n_prev": solo["n_prev"], "n_com": solo["n_com"], "n_dev": solo["n_dev"],
            "n_pag": solo["n_pag"], "n_sec": solo["n_sec"], "n_sip": solo["n_sip"], "sist": "PAG", "estado": None,
            "cruce_metodo": "SIN_CRUCE", "tes_nro_cbte": solo["nro_cbte_norm"], "tes_formulario": solo["formulario"], "tes_nro_pago": solo["nro_pago"],
            "tes_correlativo": solo["correlativo"], "tes_beneficiario": solo["beneficiario"], "tes_tipo_doc_id": solo["tipo_doc_id"],
            "tes_documento": solo["documento"], "tes_cta_acreditar": solo["cta_acreditar"], "tes_cod_banco": solo["cod_banco"],
            "tes_cuenta_origen": solo["cuenta_origen"], "tes_fecha_pago": solo["fecha_gen_pago"], "tes_fecha_confirmacion": solo["fecha_confirmacion"],
            "tes_estado": solo["estado"], "tes_total_autorizado": solo["total_autorizado"], "tes_total_liquido": solo["total_liquido"],
            "tes_glosa": solo["glosa"], "resumen": solo["glosa"],
            "estado_conciliacion": solo["motivo"].map(lambda m: "R10 SIN R9 · " + (m or "")),
            "cuenta": solo["cuenta_origen"], "banco": solo["cod_banco"]})
        base = pd.concat([base, add], ignore_index=True)

    # ---- 4) libretas: se unen por el Nº de libreta (sin ceros a la izquierda); la denominación importada tiene prioridad ----
    def _nl(x):
        return re.sub(r"\D", "", "" if x is None or (isinstance(x, float) and np.isnan(x)) else str(x)).lstrip("0")
    if libretas is not None and len(libretas):
        lb = libretas.copy()
        lb["_l"] = lb["libreta"].map(_nl)
        lb["_ph"] = lb["descripcion"].fillna("").str.startswith("(detectada")          # las 'detectadas' van al final
        lb = lb.sort_values(["_ph"]).drop_duplicates("_l")
        base["_l"] = base["libreta"].map(_nl)
        m = lb[["_l", "descripcion", "banco"]].rename(columns={"descripcion": "libreta_descripcion", "banco": "libreta_banco"})
        base = base.merge(m, on="_l", how="left").drop(columns=["_l"])
        base.loc[base["libreta_descripcion"].fillna("").str.startswith("(detectada"), "libreta_descripcion"] = None
    else:
        base["libreta_descripcion"] = None
        base["libreta_banco"] = None

    # ---- 4b) Reporte 8 (cheques): se relaciona por la clave C-31 de gasto (grupo EGA) ----
    ck_cols = ["ck_nro_cheque", "ck_nro_recibo", "ck_fecha_entregado", "ck_fecha_conciliacion", "ck_estado"]
    r8_resumen = None
    if r8 is not None and len(r8):
        from app.etl.r8_cheques import resumen_por_clave
        r8_resumen = resumen_por_clave(r8)
        base = base.merge(r8_resumen[["clave_c31"] + ck_cols], on="clave_c31", how="left")
    else:
        for c in ck_cols:
            base[c] = None

    # ---- 5) descripciones programática / partida ----
    if r7 is not None and len(r7):
        base = base.merge(r7.drop_duplicates("cat_prg")[["cat_prg", "desc_cat_prg"]], on="cat_prg", how="left")
    else:
        base["desc_cat_prg"] = None
    if r1 is not None and len(r1) and "desc_objeto" in r1:
        base = base.merge(r1.dropna(subset=["desc_objeto"]).drop_duplicates("objeto")[["objeto", "desc_objeto"]], on="objeto", how="left")
    else:
        base["desc_objeto"] = None
    base["grupo_gasto"] = base["objeto"].map(grupo_gasto)
    base["programa"] = base["prog"].map(lambda x: str(int(x)).zfill(3) if isinstance(x, str) and x.strip().isdigit() else None)
    base["desc_programa"] = base["programa"].map(programas or {})
    # PRG / PRY / ACT con el proyecto COMPLETO restaurado (el R9 lo trae truncado a 6 dígitos); pry_r9 conserva lo que imprime el SIGEP
    partes = base["cat_prg"].str.split(".", expand=True) if base["cat_prg"].notna().any() else pd.DataFrame(index=base.index, columns=[0, 1, 2])
    base["prg"], base["pry"], base["act"] = partes[0], partes[1], partes[2]
    base["pry_r9"] = base["cat_prg_r9"].str.split(".").str[1] if "cat_prg_r9" in base else None
    base["desc_fte"] = base["fte"].map(fuentes or {})
    base["desc_org"] = base["org"].map(organismos or {})
    # medio de pago: transferencia (R10) o cheque/otro medio (pago del R9 sin registro en R10)
    es_tr = base["cruce_metodo"].notna()
    base["medio_pago"] = np.where(es_tr, "Transferencia", np.where(base["sist"].eq("PAG"), "Cheque / otro medio", ""))
    base["nro_transferencia"] = base["tes_nro_pago"].where(es_tr)
    base["nro_cheque"] = base["nro_pago"].where(~es_tr & base["sist"].eq("PAG"))
    con_ck = base["ck_nro_cheque"].notna()
    base["nro_cheque"] = base["ck_nro_cheque"].where(con_ck, base["nro_cheque"])           # el Nº de cheque del Reporte 8 tiene prioridad
    base["medio_pago"] = np.where(con_ck & ~es_tr, "Cheque", base["medio_pago"])

    # ---- 6) estadísticas de conciliación ----
    pag = docs[(docs["sist"] == "PAG") & (docs["tipo_mov"] == "Original")]
    matched_seq = set(cz.loc[cz["doc_seq"].notna(), "doc_seq"].astype(int))
    pag_ok = pag[pag["doc_seq"].isin(matched_seq)]
    pag_no = pag[~pag["doc_seq"].isin(matched_seq)]
    tot_pag_monto = float(pag["total_autorizado"].sum())
    st = dict(
        r9_docs_pago=len(pag), r9_docs_pago_con_r10=len(pag_ok), r9_docs_pago_sin_r10=len(pag_no),
        pct_conciliacion_cantidad=round(100 * len(pag_ok) / len(pag), 2) if len(pag) else 0.0,
        pct_conciliacion_monto=round(100 * float(pag_ok["total_autorizado"].sum()) / tot_pag_monto, 2) if tot_pag_monto else 0.0,
        monto_pago_sin_r10=round(float(pag_no["total_autorizado"].sum()), 2),
        r10_registros=len(r10c), r10_cruzados=int((r10c["metodo"] != "SIN_CRUCE").sum()),
        r10_cruce_por_c31=int((r10c["metodo"] == "C31").sum()), r10_cruce_por_nro_pago=int((r10c["metodo"] == "NRO_PAGO").sum()),
        r10_sin_cruce=int((r10c["metodo"] == "SIN_CRUCE").sum()),
        r10_sin_cruce_sip=int(((r10c["metodo"] == "SIN_CRUCE") & r10c["es_sip"]).sum()),
        r10_sin_cruce_anulado=int(((r10c["metodo"] == "SIN_CRUCE") & ~r10c["es_sip"] & r10c["estado"].fillna("").str.startswith("ANULADO")).sum()),
        r10_sin_cruce_otros=int(((r10c["metodo"] == "SIN_CRUCE") & ~r10c["es_sip"] & ~r10c["estado"].fillna("").str.startswith("ANULADO")).sum()),
        dif_monto_cruces=int((r10c["dif_monto"].abs() > tol).sum()),
        devengados_pendientes=len(pend), monto_devengado_pendiente=round(float(pend["saldo_pendiente"].sum()), 2),
        pagos_r10_no_confirmados=int(r10c["estado"].isin(["GENERADO"]).sum()),
    )
    st["pct_r10_cruzado"] = round(100 * st["r10_cruzados"] / len(r10c), 2) if len(r10c) else 0.0

    cols = ["origen_registro", "estado_conciliacion", "tipo_mov", "regularizacion", "clave_c31", "n_prev", "n_com", "n_dev", "n_pag", "n_sec", "n_sip",
            "sist", "estado", "tipo_doc", "nro_doc", "nro_pago", "fecha_aprobacion", "fecha_firma", "resumen",
            "fte", "org", "banco", "cuenta", "libreta", "libreta_descripcion", "ue", "prg", "desc_programa", "pry", "act", "cat_prg", "desc_cat_prg", "pry_r9", "cat_prg_origen", "desc_fte", "desc_org", "medio_pago", "nro_cheque", "nro_transferencia", "ck_nro_cheque", "ck_nro_recibo", "ck_fecha_entregado", "ck_fecha_conciliacion", "ck_estado",
            "objeto", "desc_objeto", "grupo_gasto", "ent_trans", "imp_preventivo", "imp_compromiso", "imp_devengado", "imp_pago", "total_autorizado",
            "cruce_metodo", "tes_nro_cbte", "tes_formulario", "tes_nro_pago", "tes_correlativo", "tes_beneficiario", "tes_tipo_doc_id", "tes_documento",
            "tes_cta_acreditar", "tes_cod_banco", "tes_cuenta_origen", "tes_fecha_pago", "tes_fecha_confirmacion", "tes_estado",
            "tes_total_autorizado", "tes_total_liquido", "dif_monto_vs_r9", "tes_glosa"]
    for c in cols:
        if c not in base.columns:
            base[c] = None
    integral = base[cols].copy()
    integral = integral.rename(columns={"estado": "estado_doc"})
    cheques = None
    if r8 is not None and len(r8):
        cheques, st8 = _tabla_cheques(r8, integral)
        st.update(st8)
    return Cruce(integral, r10c, pend, st, cheques)


def _tabla_cheques(r8: pd.DataFrame, integral: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Tabla plana del Reporte 8 enriquecida con la categoría programática, partida, fuente y organismo del C-31 relacionado."""
    ig = integral[integral["origen_registro"] != "R10 (sin R9)"]
    ref = ig[ig["clave_c31"].notna()].groupby("clave_c31").agg(
        cat_prg=("cat_prg", "first"), desc_cat_prg=("desc_cat_prg", "first"), objeto=("objeto", "first"), fte=("fte", "first"), org=("org", "first"),
        imp_pago_r9=("imp_pago", "sum"), glosa_r9=("resumen", "first")).reset_index()
    x = r8.merge(ref, on="clave_c31", how="left")
    x["relacion"] = np.where(x["grupo"] == "ACR", "ACR · acreedor (no es gasto)", np.where(x["grupo"] == "PLA", "PLA · planilla de sueldos (se relaciona por Nro. Pago)", np.where(x["cat_prg"].notna(), "RELACIONADO CON EL C-31 DEL R9", "EGA SIN C-31 EN EL R9")))
    st = dict(r8_registros=len(r8), r8_ega=int((r8["grupo"] == "EGA").sum()), r8_acr=int((r8["grupo"] == "ACR").sum()), r8_pla=int((r8["grupo"] == "PLA").sum()),
              r8_ega_relacionados=int((x["relacion"] == "RELACIONADO CON EL C-31 DEL R9").sum()),
              r8_ega_sin_relacion=int((x["relacion"] == "EGA SIN C-31 EN EL R9").sum()),
              r8_monto_ega=round(float(x.loc[x["grupo"] == "EGA", "importe"].fillna(0).sum()), 2),
              r8_sin_conciliar=int(((x["grupo"] == "EGA") & x["fecha_conciliacion"].isna() & ~x["estado"].fillna("").str.startswith("ANULADO")).sum()),
              r8_sin_entregar=int(((x["grupo"] == "EGA") & x["fecha_entregado"].isna() & ~x["estado"].fillna("").str.startswith("ANULADO")).sum()),
              r8_anulados=int(x["estado"].fillna("").str.startswith("ANULADO").sum()))
    return x, st


# ------------------------------------------------------------------ reparación de claves truncadas por SIGEP en el R9
NO_APROBADOS = ("ELABORADO", "VERIFICADO")


def reparar_r9(det: pd.DataFrame, r1: pd.DataFrame | None, r7: pd.DataFrame | None, docs: pd.DataFrame | None = None) -> tuple[pd.DataFrame, dict]:
    """El Reporte 9 de SIGEP imprime campos truncados (se comprobó también en su versión PDF):
       * Objeto del gasto a 7 caracteres:  '2.2.2.10' -> '2.2.2.1', '1.3.1.31' -> '1.3.1.3'
       * Proyecto a 6 dígitos:  '12627058400000' -> '126270'
    Se restauran con los catálogos del R1/R7 solo cuando el candidato es ÚNICO (prefijo); si hay varios, se conserva el
    valor original y se marca como ambiguo para no inventar datos."""
    det = det.copy()
    st = {"objetos_reparados": 0, "objetos_ambiguos": 0, "cat_reparadas": 0, "cat_ambiguas": 0, "filas_cat_ambigua": 0}
    det["objeto_r9"] = det["objeto"]
    det["cat_prg_r9"] = det["cat_prg"]
    det["cat_prg_ambigua"] = False
    det["cat_prg_origen"] = "exacto"
    if r1 is not None and len(r1):
        cat = set(r1["objeto"].dropna().astype(str))
        fix = {}
        for o in det["objeto"].dropna().unique():
            if o in cat:
                continue
            cands = [c for c in cat if c.startswith(o) and len(c) == len(o) + 1]
            if len(cands) == 1:
                fix[o] = cands[0]
            elif len(cands) > 1:
                st["objetos_ambiguos"] += 1
        if fix:
            det["objeto"] = det["objeto"].replace(fix)
        st["objetos_reparados"] = len(fix)
    cats = set()
    for src in (r7, r1):
        if src is not None and len(src):
            cats |= set(src["cat_prg"].dropna())
    if cats:
        parsed = {}
        for c in cats:
            p, y, a = c.split(".")
            parsed.setdefault((p, a), []).append((y, c))
        fix, amb = {}, set()
        for c in det["cat_prg"].dropna().unique():
            if c in cats:
                continue
            p, y, a = c.split(".")
            cands = [full for yy, full in parsed.get((p, a), []) if yy.startswith(y) and len(yy) > len(y)]
            if len(cands) == 1:
                fix[c] = cands[0]
            else:
                amb.add(c)
        if fix:
            mask = det["cat_prg"].isin(fix)
            det["cat_prg"] = det["cat_prg"].replace(fix)
            det.loc[mask, "cat_prg_origen"] = "prefijo único"
        st["cat_reparadas"] = len(fix)
        if amb and docs is not None and r1 is not None and len(r1):
            from app.etl.proyectos import resolver_ambiguos
            det, st2 = resolver_ambiguos(det, docs, r1, parsed, amb)
            st["cat_resueltas_fuente_partida"] = st2["por_fuente_partida"]; st["cat_resueltas_montos"] = st2["por_montos"]
        det["cat_prg_ambigua"] = det["cat_prg"].isin(amb)
        det.loc[det["cat_prg_ambigua"], "cat_prg_origen"] = "ambigua"
        st.update(cat_ambiguas=int(det.loc[det["cat_prg_ambigua"], "cat_prg"].nunique()), filas_cat_ambigua=int(det["cat_prg_ambigua"].sum()))
    return det, st


def explicar_dif_r1_r9(totales_r1: dict, det: pd.DataFrame, docs: pd.DataFrame) -> dict:
    """Explica la diferencia R9 − R1: el R9 lista documentos en ELABORADO/VERIFICADO que el R1 aún no cuenta como ejecución."""
    x = det.merge(docs[["doc_seq", "estado"]], on="doc_seq", how="left")
    res = {}
    for col, r1k in (("imp_preventivo", "preventivo"), ("imp_compromiso", "compromiso"), ("imp_devengado", "devengado"), ("imp_pago", "pagado")):
        dif = round(float(x[col].sum()) - float(totales_r1[r1k]), 2)
        no_ap = round(float(x.loc[x["estado"].isin(NO_APROBADOS), col].sum()), 2)
        res[r1k] = dict(dif=dif, no_aprobados=no_ap, sin_explicar=round(dif - no_ap, 2))
    res["docs_no_aprobados"] = int(docs["estado"].isin(NO_APROBADOS).sum())
    return res
