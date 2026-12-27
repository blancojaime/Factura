import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest

from licenciador import core
from siim.core import license as L


@pytest.fixture()
def vend(tmp_path, monkeypatch):
    monkeypatch.setenv("SIIM_VENDOR_DIR", str(tmp_path / "v"))
    return core.generate_new()


def test_emitir_y_activar_en_la_app(vend, tmp_path):
    texto, arch = core.emitir(vend, L.machine_code(), "GAM Prueba", dias=90, carpeta=tmp_path)
    st = L.verify_license_text(texto, vend.public_key())
    assert st.estado == "LICENCIADO" and arch.read_text() == texto
    assert core.registro()[0]["cliente"] == "GAM Prueba"
    assert core.verificar(texto, vend)["maquina"] == L.machine_code()


def test_validaciones(vend, tmp_path):
    with pytest.raises(core.LicError):
        core.emitir(vend, "ABC", "X", dias=5, carpeta=tmp_path)
    with pytest.raises(core.LicError):
        core.emitir(vend, "21D9-8F59-6D4F-2152", " ", dias=5, carpeta=tmp_path)
    with pytest.raises(core.LicError):
        core.emitir(vend, "21D9-8F59-6D4F-2152", "X", carpeta=tmp_path)
    t, _ = core.emitir(vend, "", "Inst", perpetua=True, universal=True, carpeta=tmp_path)
    assert L.verify_license_text(t, vend.public_key()).estado == "LICENCIADO"          # universal: cualquier equipo


def test_importar_clave_y_ventana(vend, tmp_path, qtbot=None):
    from PySide6.QtWidgets import QApplication
    a = QApplication.instance() or QApplication([])
    core.export_private(tmp_path / "k.pem")
    os_k = core.import_private(tmp_path / "k.pem")
    assert core.fingerprint(os_k) == core.fingerprint(vend)
    with pytest.raises(core.LicError):
        (tmp_path / "x.pem").write_text("no es clave")
        core.import_private(tmp_path / "x.pem")
    from licenciador.app import Ventana
    w = Ventana()
    w.codigo.setText(L.machine_code()); w.cliente.setText("GAM Demo"); w.emitir.__func__  # noqa
    import licenciador.app as A
    A.msg = lambda *a, **k: None
    w.emitir()
    assert w.salida.toPlainText().startswith("SIIM1.")
    assert w.tabla.rowCount() >= 1


def test_clave_publica_incluida_es_valida():
    from cryptography.hazmat.primitives import serialization
    from pathlib import Path
    pem = (Path(__file__).resolve().parent.parent / "siim" / "resources" / "license_pub.pem").read_bytes()
    assert serialization.load_pem_public_key(pem) is not None
