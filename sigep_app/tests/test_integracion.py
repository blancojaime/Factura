"""Prueba de integración con reportes SIGEP reales. Se omite si no se define SIGEP_SAMPLES.

  SIGEP_SAMPLES=/ruta/con/1.xlsx,7.xlsx,9.xlsx,10.pdf,Devengado.pdf  python -m pytest tests/test_integracion.py -s
Los archivos se clasifican solos por contenido (detectar_tipo)."""
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
SAMPLES = os.environ.get("SIGEP_SAMPLES")
pytestmark = pytest.mark.skipif(not SAMPLES, reason="defina SIGEP_SAMPLES con la carpeta de reportes reales")


def test_pipeline_real(tmp_path):
    from app.database.db import Database
    from app.service import Servicio, detectar_tipo
    files = {}
    for f in Path(SAMPLES).iterdir():
        t = detectar_tipo(f)
        if t:
            files[t] = str(f)
    assert {"R1", "R9", "R10"} <= set(files), files
    sv = Servicio(Database(tmp_path / "t.db"))
    res = sv.procesar(files, "2026-11-24")
    assert res.cruce.stats["dif_monto_cruces"] == 0
    assert res.auditoria is None or res.auditoria["ok"]
    assert res.cruce.stats["pct_conciliacion_cantidad"] > 90
    assert len(sv.exportar_tablas_planas(res, tmp_path)) == 3
    assert len(sv.generar_informes(res, tmp_path)) >= 3
    res2 = sv.cargar_proceso(res.proceso_id)                     # persistencia: recarga idéntica
    assert round(res2.ind.totales["devengado"], 2) == round(res.ind.totales["devengado"], 2)
