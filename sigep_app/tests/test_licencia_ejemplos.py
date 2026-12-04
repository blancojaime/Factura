"""Licencias (firma Ed25519, equipo, vigencia, prueba) y pipeline completo con los ejemplos sintéticos de /ejemplos."""
import base64
import json
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from cryptography.hazmat.primitives import serialization as ser
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from app import licencia


@pytest.fixture()
def lic(tmp_path, monkeypatch):
    monkeypatch.setenv("SIGEP_DATA_DIR", str(tmp_path))
    k = Ed25519PrivateKey.generate()
    monkeypatch.setattr(licencia, "PUBLIC_KEY_B64", base64.b64encode(k.public_key().public_bytes(ser.Encoding.Raw, ser.PublicFormat.Raw)).decode())

    def emitir(maquina=None, vence=None, cliente="GAM Prueba"):
        datos = json.dumps({"v": 1, "cliente": cliente, "entidad": cliente, "emitida": "2026-01-01", "vence": vence, "maquina": maquina or licencia.machine_id()},
                           ensure_ascii=False, separators=(",", ":")).encode()
        return "JB1-" + licencia._b64e(datos) + "." + licencia._b64e(k.sign(datos))
    return emitir


def test_licencia_valida_y_activacion(lic):
    venc = (date.today() + timedelta(days=100)).isoformat()
    e = licencia.activar(lic(vence=venc))
    assert e.ok and e.modo == "licenciada" and e.dias_restantes == 100
    assert licencia.estado().modo == "licenciada"


def test_licencia_rechazos(lic):
    assert not licencia.verificar_clave(lic() + "x").ok                            # firma alterada
    assert "otro equipo" in licencia.verificar_clave(lic(maquina="AAAA-BBBB-CCCC-DDDD")).mensaje
    assert licencia.verificar_clave(lic(vence=(date.today() - timedelta(days=1)).isoformat())).modo == "vencida"
    assert licencia.verificar_clave(lic(maquina="*")).ok                            # licencia no atada a equipo
    assert not licencia.verificar_clave("cualquier cosa").ok


def test_prueba_y_vencimiento(lic):
    assert licencia.estado().modo == "prueba"
    assert not licencia.estado(date.today() + timedelta(days=licencia.TRIAL_DAYS + 2)).ok


def test_llave_publica_real_incluida():
    assert len(base64.b64decode(licencia.PUBLIC_KEY_B64)) == 32


EJ = Path(__file__).resolve().parent.parent / "ejemplos"


@pytest.mark.skipif(not EJ.exists(), reason="sin carpeta ejemplos")
def test_pipeline_con_ejemplos(tmp_path):
    from app.database.db import Database
    from app.service import Servicio, detectar_tipo
    files = {detectar_tipo(f): str(f) for f in EJ.iterdir() if detectar_tipo(f)}
    assert set(files) == {"R1", "R7", "R8", "R9", "R10", "CTRL"}
    res = Servicio(Database(tmp_path / "t.db")).procesar(files, "2026-06-30")
    t, c = res.ind.totales, res.cruce.stats
    assert round(t["pres_vigente"], 2) == 1915000.0 and round(t["devengado"], 2) == 952801.5 and round(t["pagado"], 2) == 709801.5
    assert (c["r9_docs_pago"], c["r9_docs_pago_con_r10"], c["r10_cruce_por_c31"], c["r10_cruce_por_nro_pago"]) == (20, 18, 15, 17)   # 17 líneas R10 (planillas colectivas)
    assert (c["r10_sin_cruce_sip"], c["r10_sin_cruce_anulado"], c["devengados_pendientes"]) == (2, 1, 4)
    assert res.auditoria["ok"] and c["dif_monto_cruces"] == 0
    assert res.explic["devengado"]["sin_explicar"] == 0 and res.explic["devengado"]["no_aprobados"] == 6600.0
