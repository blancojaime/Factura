"""Restauración del proyecto completo (R9), PRG/PRY/ACT, fuentes y organismos."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from app.database.db import Database, norm_codigo
from app.etl.proyectos import repartir_por_montos

EJ = Path(__file__).resolve().parent.parent / "ejemplos"


def test_repartir_por_montos_exacto_y_unico():
    # coincidencia exacta uno a uno
    r = repartir_por_montos([(1, (100, 0, 0, 0)), (2, (250, 0, 0, 0))], [("A", (250, 0, 0, 0)), ("B", (100, 0, 0, 0))])
    assert r == {1: "B", 2: "A"}
    # reparto por subconjunto único: A = i1 + i2
    items = [(1, (10, 10, 10, 10)), (2, (20, 20, 20, 20)), (3, (5, 5, 5, 0))]
    r = repartir_por_montos(items, [("A", (30, 30, 30, 30)), ("B", (5, 5, 5, 0))])
    assert r == {1: "A", 2: "A", 3: "B"}
    # ambiguo: dos items idénticos y dos candidatos idénticos -> no se inventa nada
    assert repartir_por_montos([(1, (7, 0, 0, 0)), (2, (7, 0, 0, 0))], [("A", (7, 0, 0, 0)), ("B", (7, 0, 0, 0))]) == {}


def test_norm_codigo():
    assert norm_codigo("020") == "20" and norm_codigo(41.0) == "41" and norm_codigo(" 113 ") == "113" and norm_codigo("AB") == "AB"


@pytest.mark.skipif(not EJ.exists(), reason="sin ejemplos")
def test_fuentes_organismos_importacion(tmp_path):
    db = Database(tmp_path / "a.db")
    assert db.import_catalogo_excel("catalogo_fuente", EJ / "Config_Fuentes_Ejemplo.xlsx")[0] == 2
    assert db.import_catalogo_excel("catalogo_organismo", EJ / "Config_Organismos_Ejemplo.xlsx")[0] == 3
    db2 = Database(tmp_path / "b.db")
    r = db2.import_fuentes_organismos_excel(EJ / "Config_Fuentes_y_Organismos_Ejemplo.xlsx")
    assert r["fuente"][0] == 2 and r["organismo"][0] == 3
    assert db2.get_catalogo("catalogo_fuente") == db.get_catalogo("catalogo_fuente") and db2.get_catalogo("catalogo_organismo")["113"] == "Coparticipación Tributaria"
    with pytest.raises(ValueError):
        db2.import_fuentes_organismos_excel(EJ / "Config_Programas_Ejemplo.xlsx")          # 2 columnas: no sirve para el formato de 4


@pytest.mark.skipif(not EJ.exists(), reason="sin ejemplos")
def test_proyecto_completo_prg_pry_act_y_denominaciones(tmp_path):
    from app.service import Servicio
    db = Database(tmp_path / "t.db")
    db.import_catalogo_excel("catalogo_fuente", EJ / "Config_Fuentes_Ejemplo.xlsx"); db.import_catalogo_excel("catalogo_organismo", EJ / "Config_Organismos_Ejemplo.xlsx")
    db.import_programas_excel(EJ / "Config_Programas_Ejemplo.xlsx")
    files = {k: str(EJ / v) for k, v in {"R1": "1_Ejecucion_Presupuestaria.xlsx", "R7": "7_Estructura_Programatica.xlsx", "R9": "9_Ejecucion_Prev_Com_Dev_Pag.xlsx",
                                         "R10": "10_Pago_Beneficiarios.pdf", "CTRL": "Devengado_por_CatProg.pdf"}.items()}
    res = Servicio(db).procesar(files, "2026-06-30")
    # R1 descompuesto en PRG, PRY, ACT; su unión es la categoría programática
    ej = res.ej.df
    assert (ej["prg"] + "." + ej["pry"] + "." + ej["act"] == ej["cat_prg"]).all() and ej["desc_fte"].notna().all() and ej["desc_org"].notna().all()
    # R9 integral: proyecto COMPLETO y su denominación (el R9 lo trae truncado a 6 dígitos)
    ig = res.cruce.integral
    proy = ig[ig["pry"].fillna("0") != "0"]
    assert set(proy["pry"]) == {"12627058400000", "12627059200000", "12627060000000"} and (proy["pry_r9"] == "126270").all()
    assert set(proy.groupby("pry")["cat_prg_origen"].first()) == {"montos", "fuente y partida"}
    assert proy.loc[proy["pry"] == "12627058400000", "desc_cat_prg"].str.startswith("CONSTRUCCIÓN AULAS").all()
    assert (ig["cat_prg_origen"].fillna("") != "ambigua").all()
    # ejecución por proyecto idéntica a la del R1 (la restauración es correcta)
    r1 = ej.groupby("cat_prg")[["devengado", "pagado"]].sum()
    r9 = ig[ig["estado_doc"].isin(["APROBADO", "FIRMADO", "CONCILIADO", "ENTREGADO"])].groupby("cat_prg")[["imp_devengado", "imp_pago"]].sum()
    for c in ("100.12627058400000.000", "100.12627059200000.000", "100.12627060000000.000"):
        assert round(r9.loc[c, "imp_devengado"], 2) == round(r1.loc[c, "devengado"], 2) and round(r9.loc[c, "imp_pago"], 2) == round(r1.loc[c, "pagado"], 2)
    # medio de pago y denominaciones en el integral
    assert {"Transferencia", "Cheque / otro medio"} <= set(ig["medio_pago"]) and ig["desc_fte"].notna().any() and ig["nro_transferencia"].notna().any() and ig["nro_cheque"].notna().any()


@pytest.mark.skipif(not EJ.exists(), reason="sin ejemplos")
def test_informe_general_a_especifico(tmp_path):
    import pymupdf
    from app.service import Servicio
    db = Database(tmp_path / "t.db")
    db.import_programas_excel(EJ / "Config_Programas_Ejemplo.xlsx")
    files = {k: str(EJ / v) for k, v in {"R1": "1_Ejecucion_Presupuestaria.xlsx", "R7": "7_Estructura_Programatica.xlsx", "R9": "9_Ejecucion_Prev_Com_Dev_Pag.xlsx", "R10": "10_Pago_Beneficiarios.pdf"}.items()}
    sv = Servicio(db)
    res = sv.procesar(files, "2026-06-30")
    out = sv.generar_informes(res, tmp_path / "o", excel=False)
    pdf = [p for p in out if p.suffix == ".pdf"][0]
    doc = pymupdf.open(pdf)
    txt = "\n".join(pg.get_text() for pg in doc)
    orden = ["Ejecución presupuestaria por Programa", "Ejecución presupuestaria por Categoría Programática", "Organismo Financiador", "Ejecución presupuestaria por Partidas",
             "Ejecución presupuestaria detallada por comprobante C-31"]
    pos = [txt.index(o) for o in orden]
    assert pos == sorted(pos)                                                                   # de lo general a lo específico
    assert txt.count("Interpretación de los datos") >= 5 and txt.count("Recomendaciones de estrategia de ejecución") >= 5 and txt.count("Conclusión") >= 5
    assert any(pg.rect.width > pg.rect.height for pg in doc)                                    # el detalle va en hojas apaisadas
