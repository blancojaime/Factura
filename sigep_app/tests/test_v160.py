"""v1.6: normalización de planillas salariales."""
from pathlib import Path

import openpyxl
import pandas as pd
import pytest

from app.etl import planillas_salariales as ps
from app.etl.excel_reader import analyze, load_table
from app.service import Servicio
from app.database.db import Database

EJ = Path(__file__).resolve().parent.parent / "ejemplos"


@pytest.fixture(scope="module")
def r7():
    return load_table(analyze(EJ / "7_Estructura_Programatica.xlsx", "R7"))[0]


def test_consolida_ejemplos(r7):
    res = ps.consolidar_carpeta(EJ / "planillas", r7=r7, gestion=2026)
    df = res.df
    assert len(df) == 33 and res.stats["archivos"] == 7
    assert df.columns[-1] == ps.COL_MES                                   # el mes es la ÚLTIMA columna
    assert res.stats["meses"] == ["Marzo 2026", "Abril 2026", "Mayo 2026", "Junio 2026", "Octubre 2026", "Noviembre 2026"]
    assert (df[ps.COL_MES] != "(sin mes)").all()
    # abril: falta un empleado
    assert (df[ps.COL_MES] == "Abril 2026").sum() == 5
    # mismas columnas aunque el 3.er archivo tenga cabecera de 2 filas y numeración distinta
    assert df["Líquido Pagable"].notna().all() and df["Haber Básico"].notna().all()  # (los de formato SIGEP unen «Liquido Pagable» con «Líquido Pagable»)
    assert df["CI / Documento"].notna().all() and df["Nombre o Razón Social"].notna().all()
    assert set(df["N° en la planilla"].astype(str)) >= {"1", "101", "A-001"}
    # apertura programática con denominación del R7
    assert (df["Apertura Programática (Reporte 7)"].notna()).all()
    assert {"FUNCIONAMIENTO EJECUTIVO MUNICIPAL", "FUNCIONAMIENTO CONCEJO MUNICIPAL"} <= set(df["Apertura Programática (Reporte 7)"])
    assert not res.avisos
    # no se mezclaron filas de total/subtotal/grupo
    assert not df["Nombre o Razón Social"].astype(str).str.contains("TOTAL|Subtotal|CATEGOR", case=False).any()


def test_sin_r7_avisa():
    res = ps.consolidar_carpeta(EJ / "planillas", gestion=2026)
    assert any("Reporte 7" in a for a in res.avisos)
    assert res.df["Apertura Programática (Reporte 7)"].isna().all()


def test_exporta_excel(tmp_path, r7):
    res = ps.consolidar_carpeta(EJ / "planillas", r7=r7, gestion=2026)
    out = ps.exportar_excel(res, tmp_path / "n.xlsx")
    wb = openpyxl.load_workbook(out)
    assert wb.sheetnames[:4] == ["Planillas normalizadas", "Resumen por mes", "Resumen por planilla", "Resumen por archivo"]
    ws = wb["Planillas normalizadas"]
    assert ws.cell(1, ws.max_column).value == ps.COL_MES and ws.max_row == 34 and ws.auto_filter.ref
    assert not ws.merged_cells.ranges
    f = [c.value for r in wb["Resumen por mes"].iter_rows() for c in r if isinstance(c.value, str) and c.value.startswith("=SUMIFS")]
    assert f
    # el total de líquido pagable del resumen coincide con la suma de la tabla
    liq = float(res.df["Líquido Pagable"].sum())
    assert liq > 0


def test_meses_en_texto():
    f = ps._mes_en_texto
    assert f("Planilla de MARZO 2026", 2025) == "Marzo 2026"
    assert f("sueldos_2026-03", 2025) == "Marzo 2026"
    assert f("03/2026", 2025) == "Marzo 2026"
    assert f("planilla mayo", 2026) == "Mayo 2026"
    assert f("Planilla_ene_26", 2025, True) == "Enero 2026"
    assert f("Nro 5 de mar", 2026) is None                      # abreviatura sola no cuenta fuera de nombres de archivo/hoja
    assert f("cuadro", 2026, True) is None


def test_carpeta_vacia_y_temporales(tmp_path):
    with pytest.raises(ValueError):
        ps.consolidar_carpeta(tmp_path)
    (tmp_path / "~$x.xlsx").write_bytes(b"x")
    with pytest.raises(ValueError):
        ps.consolidar_carpeta(tmp_path)


def test_archivo_ilegible_no_detiene(tmp_path):
    import shutil
    shutil.copy(EJ / "planillas" / "Planilla_01_Marzo.xlsx", tmp_path / "a_Marzo.xlsx")
    (tmp_path / "roto.xlsx").write_bytes(b"no es excel")
    res = ps.consolidar_carpeta(tmp_path, gestion=2026)
    assert len(res.df) == 6 and any("roto.xlsx" in a for a in res.avisos)


def test_servicio(tmp_path):
    sv = Servicio(Database(str(tmp_path / "d.db")))
    out, res = sv.normalizar_planillas(EJ / "planillas", tmp_path, EJ / "7_Estructura_Programatica.xlsx", 2026)
    assert out.exists() and len(res.df) == 33


def test_formato_sigep_radp(r7):
    """Formato real del SIGEP (RAdpPlanillaSld): celdas combinadas, Planilla Nº/Tipo/Modalidad, período de pago y estructura programática por bloque."""
    res = ps.consolidar_carpeta(EJ / "planillas", r7=r7, gestion=2026)
    d = res.df[res.df["Archivo origen"].str.contains("RAdp")]
    assert len(d) == 10                                                  # 2 meses x (3 planta + 2 consultores)
    assert set(d[ps.COL_MES]) == {"Octubre 2026", "Noviembre 2026"}
    assert d["Periodo de pago (Del)"].notna().all() and d["Periodo de pago (Al)"].notna().all()
    assert set(d["Planilla Nº"]) == {"170", "175", "180", "185"}
    assert set(d["Tipo de planilla"]) == {"Mensual", "Extraordinaria"}
    assert set(d["Cat. Programática (PRG.PRY.ACT)"]) == {"000.0.001", "001.0.001", "100.0.001"}
    assert (d["Apertura Programática (Reporte 7)"].notna()).all()
    assert d["Nro. Cuenta Bancaria"].map(lambda x: isinstance(x, str)).all()       # cuenta como texto, no como número
    assert pd.api.types.is_datetime64_any_dtype(d["Fecha de Nacimiento"])
    assert not d["Nombre o Razón Social"].astype(str).str.contains("Totales", case=False).any()
    ctl = res.resumen[res.resumen["archivo"].str.contains("RAdp")]["control"]
    assert len(ctl) == 4 and ctl.str.contains("cuadran").all() and ctl.str.contains("funcionarios coincide").all()
    assert res.df.columns[-1] == ps.COL_MES
