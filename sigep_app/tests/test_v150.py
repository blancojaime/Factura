"""v1.5: Reporte 8 (cheques), hojas Planillas / Preventivos y compromisos, informe de planillas."""
import sys
from pathlib import Path

import openpyxl
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
EJ = Path(__file__).resolve().parent.parent / "ejemplos"
pytestmark = pytest.mark.skipif(not EJ.exists(), reason="sin carpeta ejemplos")


@pytest.fixture(scope="module")
def corrida(tmp_path_factory):
    from app.database.db import Database
    from app.service import Servicio, detectar_tipo
    out = tmp_path_factory.mktemp("v150")
    files = {detectar_tipo(f): str(f) for f in EJ.iterdir() if detectar_tipo(f)}
    sv = Servicio(Database(out / "t.db"))
    res = sv.procesar(files, "2026-06-30")
    return sv, res, out


def test_parser_r8_formato_sigep():
    from app.etl import r8_cheques
    r = r8_cheques.parse_r8_excel(EJ / "8_Reporte_Cheques.xlsx")
    df = r.df
    assert set(df["grupo"]) == {"ACR", "EGA", "PLA"}
    assert df.loc[df.grupo == "ACR", "clave_c31"].isna().all()               # los ACR no se relacionan con el gasto
    assert df.loc[df.grupo == "EGA", "clave_c31"].notna().all()
    assert df.loc[df.grupo == "PLA", "nro_pago"].notna().all()
    res = r8_cheques.resumen_por_clave(df)
    assert res["clave_c31"].is_unique and (~res["ck_estado"].fillna("").str.startswith("ANULADO")).all()   # cheque vigente, no el anulado


def test_r8_en_integral_y_tablas(corrida):
    sv, res, out = corrida
    c = res.cruce.stats
    assert c["r8_ega_relacionados"] == c["r8_ega"] and c["r8_ega_sin_relacion"] == 0
    ig = res.cruce.integral
    assert ig["ck_nro_cheque"].notna().sum() >= 10 and {"ck_nro_recibo", "ck_fecha_entregado", "ck_fecha_conciliacion", "ck_estado"} <= set(ig.columns)
    assert round(res.ind.totales["devengado"], 2) == 952801.5                  # el R8 no altera la ejecución
    assert c["dif_monto_cruces"] == 0
    files = sv.exportar_tablas_planas(res, out)
    assert len(files) == 4 and any("Reporte8_Cheques" in f.name for f in files)


def test_hojas_anexos_planillas_y_prev_comp(corrida):
    sv, res, out = corrida
    p = [f for f in sv.generar_informes(res, out) if f.name.startswith("Anexos")][0]
    wb = openpyxl.load_workbook(p)
    assert "Planillas" in wb.sheetnames and "Prev y Compromisos" in wb.sheetnames
    ws = wb["Planillas"]
    hd = [c.value for c in ws[4]]
    assert {"Total Aprobado", "Retenido", "Líquido Pagado"} <= set(hd)
    assert any(isinstance(r[0], str) and r[0].startswith("Subtotal") for r in ws.iter_rows(values_only=True))
    det = wb["Detalle C-31"]
    assert any("Nº Cheque" in [c.value for c in row] for row in det.iter_rows(min_row=1, max_row=6))
    pl = res.ind.planillas
    assert round(pl["liquido"].sum(), 2) == 282255.0 and pl["beneficiario"].nunique() == 6
    pc = res.ind.prev_comp
    assert len(pc) and (pc["saldo_pagar"].round(2) == (pc["devengado"] - pc["pagado"]).round(2)).all()


def test_informe_planillas(corrida):
    sv, res, out = corrida
    fs = [f.name for f in sv.generar_informes(res, out)]
    assert any(n.startswith("Informe_Planillas") and n.endswith(".docx") for n in fs)
    assert any(n.startswith("Informe_Planillas") and n.endswith(".pdf") for n in fs)
    from app.reports.informe_planillas import _omisiones
    from app.reports.extras import planillas_resumen
    om = _omisiones(planillas_resumen(res.ind.planillas))
    assert list(om["beneficiario"]) == ["FERNANDEZ LIMACHI RENE"]               # el empleado sin pago en abril


def test_persistencia_r8(corrida):
    sv, res, out = corrida
    r2 = sv.cargar_proceso(res.proceso_id)
    assert len(r2.cruce.cheques) == len(res.cruce.cheques) and len(r2.ind.planillas) == len(res.ind.planillas)


def test_sin_r8_no_falla(tmp_path):
    """El Reporte 8 es opcional: sin él todo funciona (3 tablas planas, sin hojas de cheque)."""
    from app.database.db import Database
    from app.service import Servicio, detectar_tipo
    files = {detectar_tipo(f): str(f) for f in EJ.iterdir() if detectar_tipo(f)}
    files.pop("R8")
    sv = Servicio(Database(tmp_path / "t.db"))
    res = sv.procesar(files, "2026-06-30")
    assert res.r8 is None and res.cruce.cheques is None
    assert len(sv.exportar_tablas_planas(res, tmp_path)) == 3
    assert len(sv.generar_informes(res, tmp_path)) >= 5
    assert res.cruce.integral["ck_nro_cheque"].isna().all()
