"""Pruebas del núcleo con datos sintéticos (ejecutar:  python -m pytest -q)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import openpyxl
import pandas as pd

from app.database.db import Database
from app.etl import excel_reader
from app.etl.columns import suggest_mapping
from app.etl.keys import clave_c31, norm_cat_prg, norm_cbte
from app.etl.merge import construir_cruce, consolidar_ejecucion, reparar_r9
from app.etl.r9_parser import parse_r9_excel
from app.reports import excel_out, indicadores, informe, pdf_report, word_report
from app.utils.numfmt import fmt_bo, parse_amount


# ---------------------------------------------------------------- utilidades
def test_formato_boliviano():
    assert fmt_bo(1250430.5) == "1.250.430,50"
    assert fmt_bo(-3477600) == "-3.477.600,00"
    assert fmt_bo(0.004) == "0,00"
    assert fmt_bo(None) == ""


def test_parse_amount():
    assert parse_amount("(3,477,600.00)") == -3477600.0
    assert parse_amount("3,499.60", "us") == 3499.6
    assert parse_amount("1.250.430,50") == 1250430.5
    assert parse_amount("abc") is None


def test_claves():
    assert norm_cat_prg(" 000 0  001") == "000.0.001"
    assert norm_cat_prg(" 130 12627051100000  000") == "130.12627051100000.000"
    assert norm_cat_prg("210.0.2") == "210.0.002"
    assert clave_c31(113, 1, 1, 1, 0, 0) == "113.1.1.1.0.0"
    assert norm_cbte("113.1.1.1.0.0") == ("113.1.1.1.0.0", "C31")
    assert norm_cbte("132.0") == ("132.0", "PLANILLA")


# ---------------------------------------------------------------- mapeo de columnas
def test_mapeo_alias_y_fuzzy():
    heads = ["Entidad", "Categoría Programática", "Partida", "Presupuesto Vigente", "Deveng.", "Pagos Acumulados", "Modificaciones Aprob."]
    m = suggest_mapping("R1", heads)
    assert m.items["cat_prg"].status == "exacto" and m.items["cat_prg"].index == 1
    assert m.items["objeto"].index == 2
    assert m.items["mod_aprobadas"].status == "sugerido"          # fuzzy: requiere confirmación
    assert "pagado" in m.missing_required                           # no emparejado: el usuario debe elegir
    m2 = suggest_mapping("R1", heads, overrides={"pagado": 5})
    assert m2.items["pagado"].index == 5


# ---------------------------------------------------------------- R1/R7 con celdas combinadas y basura
def _libro_r1(path):
    wb = openpyxl.Workbook(); ws = wb.active
    ws.append(["REPORTE DE EJECUCIÓN - ENTIDAD X"]); 
    ws.append([None, "Entidad", "DA", "UE", "Cat. Prg.", "FTE", "Org.", "Objeto", "Descripcion Objeto Del Gasto", "Presupuesto Inicial", "Mod. Aprobadas",
               "Presup. Vig.", "Preventivo", "Compromiso", "Devengado", "Pagado", "Saldo Por Pagar"])
    ws.append([None, "1", "1", "1", " 000 0  001", "20", "210", "2.1.2", "Energía", 0, 100, 100, 50, 40, 30, 20, 10])
    ws.append([None, "1", "1", "1", " 000 0  001", "20", "210", "2.2.2.10", "Viáticos largos", 0, 200, 200, 0, 0, 0, 0, 0])
    ws.merge_cells("I4:I5")
    ws.append([None, None, None, None, None, None, None, None, "continuación del texto combinado", None])
    ws.append([None, "Subtotal", None, None, None, None, None, None, None, 0, 300, 300, 50, 40, 30, 20, 10])
    ws.append([None, "Entidad", "DA", "UE", "Cat. Prg.", "FTE", "Org.", "Objeto", "Descripcion Objeto Del Gasto", "Presupuesto Inicial", "Mod. Aprobadas",
               "Presup. Vig.", "Preventivo", "Compromiso", "Devengado", "Pagado", "Saldo Por Pagar"])   # cabecera repetida por salto de página
    ws.append([None, "1", "1", "1", " 001 0  001", "41", "113", "3.9.5", "Útiles", 10, 0, 10, 0, 0, 0, 0, 0])
    wb.save(path)


def test_limpieza_r1(tmp_path):
    f = tmp_path / "r1.xlsx"; _libro_r1(f)
    an = excel_reader.analyze(f, "R1")
    df, st = excel_reader.load_table(an)
    assert len(df) == 3
    assert st.descartadas.get("subtotal/total") == 1 and st.descartadas.get("cabecera repetida") == 1
    assert set(df["cat_prg"]) == {"000.0.001", "001.0.001"}
    assert df["pres_vigente"].sum() == 310 and pd.api.types.is_string_dtype(df["objeto"])
    assert (df["grupo"].isin(["2", "3"])).all()


# ---------------------------------------------------------------- R9 jerárquico
def _libro_r9(path):
    wb = openpyxl.Workbook(); ws = wb.active
    def put(row, cols_vals):
        r = [None] * 31
        for c, v in cols_vals.items():
            r[c] = v
        ws.append(r)
    doc_lab = {0: "Tipo ", 2: "Tipo ", 5: "Ent.", 7: "DA", 9: "Nº Prev.", 12: "Nº ", 13: "Nº ", 14: "Nº ", 15: "Sec. ", 16: "C. ", 19: "Sist", 20: "Tipo Doc. ",
               21: "Nº Doc. ", 22: "Nº de ", 23: "Fecha de Aprobación", 26: "Total Autorizado", 27: "Deducciones ", 28: "Multas", 29: "Liquido Pagable", 30: "Estado"}
    blk_lab = {3: "Fte.", 6: "Org.", 8: "Banco", 12: "Cuenta", 15: "Libreta"}
    det_lab = {3: "UE", 6: "Prog.", 8: "Proy.", 10: "Act.", 12: "Obj.", 13: "Ent. Trans.", 15: "Importe Preventivo", 18: "Importe Compromiso", 21: "Importe Devengado", 24: "Importe Pago"}
    def doc(prev, com, dev, pag, sec, sist, nropago, tot, estado, lines):
        put(0, doc_lab)
        put(0, {0: "Original", 2: "NO", 5: 1262, 7: 1, 9: prev, 12: com, 13: dev, 14: pag, 15: sec, 16: 4, 19: sist, 20: 74, 21: "99", 22: nropago,
                23: pd.Timestamp("2026-03-01 10:00:00").to_pydatetime(), 26: tot, 27: 0, 28: 0, 29: tot, 30: estado})
        total = [0, 0, 0, 0]
        for fte, org, obj, vals in lines:
            put(0, blk_lab); put(0, {3: fte, 6: org, 8: 1014, 12: "10000011486467", 15: "01262014101"})
            put(0, det_lab); put(0, {3: 1, 6: 210, 8: "0", 10: 2, 12: obj, 13: 0, 15: vals[0], 18: vals[1], 21: vals[2], 24: vals[3]})
            put(0, {13: "Total:", 15: vals[0], 18: vals[1], 21: vals[2], 24: vals[3]})
            total = [a + b for a, b in zip(total, vals)]
        put(0, {13: "Total Documento:", 15: total[0], 18: total[1], 21: total[2], 24: total[3]})
        put(0, {1: "Resumen:", 4: "REGISTRO DE PRUEBA"})
        return total
    t1 = doc(1, 0, 0, 0, 0, "EGA", None, 1000, "APROBADO", [(41, 113, "3.1.1.3", (600, 0, 0, 0)), (41, 119, "3.1.1.3", (400, 0, 0, 0))])
    t2 = doc(1, 1, 1, 0, 0, "EGA", None, 1000, "FIRMADO", [(41, 113, "3.1.1.3", (0, 600, 600, 0)), (41, 119, "3.1.1.3", (0, 400, 400, 0))])
    t3 = doc(1, 1, 1, 1, 0, "PAG", 5551, 600, "CONCILIADO", [(41, 113, "3.1.1.3", (0, 0, 0, 600))])
    tot = [sum(x) for x in zip(t1, t2, t3)]
    put(0, {13: "Total ", 15: tot[0], 18: tot[1], 21: tot[2], 24: tot[3]})
    wb.save(path)


def test_parser_r9(tmp_path):
    f = tmp_path / "r9.xlsx"; _libro_r9(f)
    r = parse_r9_excel(f)
    assert len(r.docs) == 3 and len(r.detalle) == 5
    assert list(r.docs["clave_c31"]) == ["1.0.0.0.0.0", "1.1.1.0.0.0", "1.1.1.1.0.0"]
    assert r.stats["dif_vs_total_general"] == [0.0, 0.0, 0.0, 0.0] and r.stats["docs_con_total_inconsistente"] == 0
    assert r.stats["subtotales_bloque"] == 5 and r.detalle["cat_prg"].iloc[0] == "210.0.002"
    assert r.docs.loc[2, "nro_pago"] == "5551" and r.detalle.loc[4, "libreta"] == "01262014101"
    assert not r.needs_review


# ---------------------------------------------------------------- cruce R9-R10
def _r10(rows):
    cols = ["pagina", "entidad", "da", "tipo_formulario", "formulario", "nro_cbte", "nro_cbte_norm", "tipo_cbte", "clave_c31", "cod_banco", "cuenta_origen", "nro_pago",
            "correlativo", "tipo_doc_id", "documento", "nro_acreedor", "beneficiario", "cta_acreditar", "glosa", "fecha_gen_pago", "fecha_anulacion", "fecha_confirmacion",
            "fecha_estado", "total_autorizado", "total_liquido", "sin", "estado", "n_prev", "n_com", "n_dev", "n_pag", "n_sec", "n_sip", "es_sip"]
    df = pd.DataFrame(rows)
    for c in cols:
        if c not in df: df[c] = None
    return df[cols]


def test_cruce_c31_y_respaldo_nro_pago(tmp_path):
    f = tmp_path / "r9.xlsx"; _libro_r9(f)
    r9 = parse_r9_excel(f)
    r10 = _r10([
        dict(formulario="C", nro_cbte="1.1.1.1.0.0", nro_cbte_norm="1.1.1.1.0.0", tipo_cbte="C31", clave_c31="1.1.1.1.0.0", nro_pago="5551", beneficiario="JUAN", total_autorizado=600.0,
             total_liquido=600.0, estado="CONCILIADO", es_sip=False),
        dict(formulario=None, nro_cbte="132.0", nro_cbte_norm="132.0", tipo_cbte="PLANILLA", clave_c31=None, nro_pago="5551", beneficiario="PLANILLA", total_autorizado=600.0,
             total_liquido=600.0, estado="CONCILIADO", es_sip=False),
        dict(formulario="S", nro_cbte="0.0.31.1.0.0", nro_cbte_norm="0.0.31.1.0.0", tipo_cbte="C31", clave_c31="0.0.31.1.0.0", nro_pago="777", total_autorizado=50.0,
             total_liquido=50.0, estado="CONCILIADO", es_sip=True)])
    cz = construir_cruce(r9.docs, r9.detalle, r10)
    m = cz.cruce_r10.set_index("nro_cbte_norm")["metodo"].to_dict()
    assert m["1.1.1.1.0.0"] == "C31" and m["132.0"] == "NRO_PAGO" and m["0.0.31.1.0.0"] == "SIN_CRUCE"
    assert cz.stats["r9_docs_pago"] == 1 and cz.stats["pct_conciliacion_cantidad"] == 100.0 and cz.stats["r10_sin_cruce_sip"] == 1
    assert cz.stats["monto_devengado_pendiente"] == 400.0           # 1000 devengado - 600 pagado
    assert set(cz.integral["origen_registro"]) >= {"R9 + R10", "R10 (sin R9)"}
    assert len(cz.pendientes) == 1 and cz.pendientes.iloc[0]["saldo_pendiente"] == 400.0


def test_reparacion_claves_truncadas():
    r1 = pd.DataFrame({"objeto": ["2.2.2.10", "3.1.1.3"], "cat_prg": ["110.12627058400000.000", "000.0.001"]})
    det = pd.DataFrame({"objeto": ["2.2.2.1", "3.1.1.3"], "cat_prg": ["110.126270.000", "000.0.001"]})
    d2, st = reparar_r9(det, r1, None)
    assert list(d2["objeto"]) == ["2.2.2.10", "3.1.1.3"] and list(d2["cat_prg"])[0] == "110.12627058400000.000"
    assert st["objetos_reparados"] == 1 and st["cat_reparadas"] == 1


# ---------------------------------------------------------------- BD, Excel y reportes
def test_bd_y_libretas(tmp_path):
    db = Database(tmp_path / "t.db")
    db.upsert_libreta("1000", "01", "1014", "41", "113", "Coparticipación")
    db.upsert_libreta("1000", "01", "1014", "41", "113", "Editada")           # misma llave: actualiza
    assert len(db.list_libretas()) == 1 and db.list_libretas().iloc[0]["descripcion"] == "Editada"
    db.delete_libreta(1)
    assert len(db.list_libretas(solo_activas=True)) == 0 and len(db.list_libretas()) == 1
    db.save_entidad(nombre="GAM Prueba", gestion=2026)
    assert db.get_entidad()["nombre"] == "GAM Prueba"
    assert db.backup().exists()
    assert db.conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_exportaciones_y_informes(tmp_path):
    r1 = tmp_path / "r1.xlsx"; _libro_r1(r1)
    df, _ = excel_reader.load_table(excel_reader.analyze(r1, "R1"))
    r7 = pd.DataFrame({"cat_prg": ["000.0.001", "001.0.001"], "desc_cat_prg": ["FUNCIONAMIENTO", "CONCEJO"]})
    ej = consolidar_ejecucion(df, r7)
    assert len(ej.df) == len(df) and ej.df["desc_cat_prg"].notna().all()
    ind = indicadores.calcular(ej.df, None, "2026-03-31", 2026)
    assert ind.totales["devengado"] == 30.0
    p = excel_out.write_flat(tmp_path / "plana.xlsx", ej.df, excel_out.SPEC_EJECUCION)
    ws = openpyxl.load_workbook(p).active
    assert len(ws.merged_cells.ranges) == 0 and ws.auto_filter.ref and ws["A1"].value == "Entidad"
    hdr = {c.value: c.column_letter for c in ws[1]}
    assert isinstance(ws[hdr["Cat. Prog. (PRG.PRY.ACT)"] + "2"].value, str) and {"PRG", "PRY", "ACT"} <= set(hdr) and isinstance(ws[hdr["Presupuesto Vigente"] + "2"].value, (int, float))
    assert "Denominación del Programa" in hdr
    a = excel_out.write_anexos(tmp_path / "anexos.xlsx", ind, {"nombre": "GAM"})
    wsr = openpyxl.load_workbook(a)["Por Cat. Programática"]
    assert any(isinstance(c.value, str) and c.value.startswith("=SUM(") for row in wsr.iter_rows() for c in row)
    portada, bloques = informe.construir(ind, {"nombre": "GAM", "mae": "X"}, {})
    assert word_report.generar_docx(tmp_path / "i.docx", portada, bloques).stat().st_size > 5000
    assert pdf_report.generar_pdf(tmp_path / "i.pdf", portada, bloques).stat().st_size > 5000
