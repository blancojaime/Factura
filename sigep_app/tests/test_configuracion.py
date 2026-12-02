"""Importación de libretas (Nº + denominación) y programas presupuestarios (código + denominación) y su efecto en los reportes."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import pytest

from app.database.db import Database, norm_programa

EJ = Path(__file__).resolve().parent.parent / "ejemplos"


@pytest.fixture()
def db(tmp_path):
    return Database(tmp_path / "t.db")


def _excel(tmp_path, filas, nombre="x.xlsx"):
    f = tmp_path / nombre
    pd.DataFrame(filas).to_excel(f, header=False, index=False)
    return f


def test_programas_normalizacion():
    assert norm_programa("0") == "000" and norm_programa(210) == "210" and norm_programa(" 001 0  002") == "001" and norm_programa("9999") is None


def test_importar_programas(db, tmp_path):
    f = _excel(tmp_path, [["LISTA DE PROGRAMAS", None], ["Cód. Programa", "Denominación"], [0, "Funcionamiento"], ["210", "Educación"], [1, "Concejo"]])
    n, errs = db.import_programas_excel(f)
    assert n == 3 and not errs and db.get_programas() == {"000": "Funcionamiento", "210": "Educación", "001": "Concejo"}
    n, errs = db.import_programas_excel(_excel(tmp_path, [["Programa", "Denominación"], ["000", "Funcionamiento ACTUALIZADO"], ["xx", "inválido"]], "y.xlsx"))
    assert n == 1 and len(errs) == 1 and db.get_programas()["000"].endswith("ACTUALIZADO")      # actualiza y reporta filas inválidas
    with pytest.raises(ValueError):
        db.import_programas_excel(_excel(tmp_path, [["A", "B"], [1, 2]], "z.xlsx"))              # sin columnas reconocibles


def test_importar_libretas_solo_numero_y_denominacion(db, tmp_path):
    f = _excel(tmp_path, [["N° Libreta", "Denominación"], [1262014101, "Coparticipación"], ["01262012001", "Recursos específicos"]])
    n, errs = db.import_libretas_excel(f)
    assert n == 2 and not errs
    df = db.list_libretas()
    assert set(df["descripcion"]) == {"Coparticipación", "Recursos específicos"} and (df["nro_cuenta"] == "").all()
    # las libretas detectadas en el R9 no duplican las ya importadas aunque Excel haya perdido el cero inicial
    det = pd.DataFrame({"cuenta": ["10000011486467"], "libreta": ["01262014101"], "banco": ["1014"], "fte": ["41"], "org": ["113"]})
    assert db.libretas_desde_r9(det) == 0 and len(db.list_libretas()) == 2


@pytest.mark.skipif(not EJ.exists(), reason="sin ejemplos")
def test_ejemplos_complementan_reportes(tmp_path):
    from app.service import Servicio
    db = Database(tmp_path / "t.db")
    assert db.import_programas_excel(EJ / "Config_Programas_Ejemplo.xlsx")[0] == 6
    assert db.import_libretas_excel(EJ / "Config_Libretas_Ejemplo.xlsx")[0] == 3
    files = {"R1": EJ / "1_Ejecucion_Presupuestaria.xlsx", "R7": EJ / "7_Estructura_Programatica.xlsx", "R9": EJ / "9_Ejecucion_Prev_Com_Dev_Pag.xlsx",
             "R10": EJ / "10_Pago_Beneficiarios.pdf", "CTRL": EJ / "Devengado_por_CatProg.pdf"}
    sv = Servicio(db)
    res = sv.procesar({k: str(v) for k, v in files.items()}, "2026-06-30")
    # programas: denominación en la tabla de ejecución y en el resumen por programa
    assert res.ej.df["desc_programa"].notna().all() and len(res.ind.por_programa) == 6
    assert res.ind.por_programa.set_index("programa").loc["210", "desc_programa"].startswith("Educación")
    # libretas: denominación importada (no "detectada") en el integral y total pagado por libreta = pagado del R9
    ig = res.cruce.integral
    assert ig.loc[ig["libreta"] == "09999014101", "libreta_descripcion"].dropna().eq("Coparticipación Tributaria").all()
    assert len(db.list_libretas()) == 3                                   # no se duplicaron por el R9
    pl = res.ind.por_libreta
    assert round(pl["pagado"].sum(), 2) == round(res.det["imp_pago"].sum(), 2) and (pl["denominacion"].str.startswith("(sin") == False).all()   # noqa: E712
    # informe y Excel con las nuevas secciones
    out = sv.generar_informes(res, tmp_path / "o")
    assert any(p.name.startswith("Anexos") for p in out)
    import openpyxl
    wb = openpyxl.load_workbook([p for p in out if p.name.startswith("Anexos")][0])
    assert {"Por Programa", "Pagos por Libreta", "Cat x Fte-Org", "Detalle C-31"} <= set(wb.sheetnames)
    import pymupdf
    txt = "".join(pg.get_text() for pg in pymupdf.open([p for p in out if p.suffix == ".pdf" and p.name.startswith("Informe")][0]))
    assert "Ejecución presupuestaria por Programa" in txt and "Pagos por libreta bancaria" in txt and "Educación y Alimentación" in txt
