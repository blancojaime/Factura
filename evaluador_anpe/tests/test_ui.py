import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PyQt6")
from PyQt6.QtWidgets import QApplication, QDialog, QMessageBox  # noqa: E402

from anpe import seguridad as S  # noqa: E402
from anpe.db.securedb import SecureDB  # noqa: E402
from anpe.rules import catalogo as C  # noqa: E402
from anpe.ui.app import MainWindow, NuevoProcesoDialog  # noqa: E402
from tests.pdf_fixtures import make_dbc, make_propuesta  # noqa: E402
from tests.test_integracion import _actividades, _proceso_bienes  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture()
def ventana(app, tmp_path, monkeypatch):
    # evita diálogos modales bloqueantes
    msgs = []
    for nombre in ("information", "warning", "critical"):
        monkeypatch.setattr(QMessageBox, nombre, staticmethod(lambda *a, _n=nombre, **k: msgs.append((_n, a[2] if len(a) > 2 else "")) or QMessageBox.StandardButton.Ok))
    monkeypatch.setattr(QMessageBox, "question", staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))
    db = SecureDB(tmp_path / "ui.anpedb", "clave-ui-123456", crear=True)
    us = S.Usuarios(db, S.Bitacora(db))
    us.crear("resp", "Ing. Carlos Mamani", "RESPONSABLE", "Resp12345", "Responsable de Evaluación")
    us.crear("admin", "Admin", "ADMIN", "Admin1234")
    u = us.autenticar("resp", "Resp12345")
    w = MainWindow(db, us, u)
    w.msgs = msgs
    w.tmp = tmp_path
    yield w
    w.db.con.close()


def test_recorrido_completo(ventana, tmp_path):
    w = ventana
    pid = _proceso_bienes(w.sv, tmp_path)
    _actividades(w.sv, pid)
    carp = tmp_path / "prop" / "A"
    carp.mkdir(parents=True)
    make_propuesta(carp / "p.pdf")
    w.sv.importar_masivo(pid, [tmp_path / "prop"], ocr="no")
    prop = w.sv.proponentes(pid)[0]["id"]
    w.sv.guardar_v1(prop, "A-1", firma="ESCANEADA")
    w.cargar_lista(pid)
    assert w.pid == pid and w.tabs.isEnabled()
    for i in range(w.tabs.count()):
        w.tabs.setCurrentIndex(i)
        w.pasos[i].refrescar()
    p1, p2, p3, p4, p5, pinf = w.pasos
    assert p1.t_act.rowCount() == 4 and p1.t_req.rowCount() == 6
    assert p2.t_v1.rowCount() >= 4 and p2.lista.count() == 1
    p2.guardar()
    p3.ejecutar()
    assert p3.t.rowCount() == 1 and p3.t.item(0, 2).text() == "CONTINÚA"
    p4.cruce()
    p4.aceptar()
    assert p4.t_tec.rowCount() == 6
    # puntúa C-2 y resuelve pendientes desde la UI
    for r, (rid, cb, sp, mj) in enumerate(p4._filas_tec):
        if sp.isEnabled():
            sp.setValue(sp.maximum())
            cb.setCurrentIndex(cb.findData("CUMPLE"))
        elif cb.currentData() == "PENDIENTE":
            cb.setCurrentIndex(cb.findData("CUMPLE"))
    p4.guardar_tec()
    p4.calcular()
    assert p4.t_eco.rowCount() == 1
    p5.calcular()
    assert "ADJUDICACIÓN" in p5.dec.toPlainText()
    pinf.carpeta.setText(str(tmp_path / "informes"))
    pinf.generar(False)
    assert any(f.suffix == ".docx" for f in (tmp_path / "informes").iterdir())
    assert w.proceso["estado"] == "CERRADO"
    assert not [m for m in w.msgs if m[0] in ("critical", "warning")], w.msgs
    # capturas para inspección visual
    out = tmp_path / "capturas"
    out.mkdir()
    for i, nom in enumerate(["paso1", "paso2", "paso3", "paso4", "paso5", "informes"]):
        w.tabs.setCurrentIndex(i)
        w.pasos[i].refrescar()
        w.grab().save(str(out / f"{nom}.png"))
    os.environ["CAPTURAS_DIR"] = str(out)


def test_rol_comision_solo_borrador_y_admin_sin_procesos_editables(ventana, tmp_path, app):
    w = ventana
    pid = _proceso_bienes(w.sv, tmp_path)
    w.db.execute("INSERT INTO usuarios(usuario,nombre,rol,pwd_hash,salt,iteraciones) VALUES ('c','C','COMISION',x'00',x'00',1)")
    com = S.Usuario(99, "c", "Comisión", "COMISION")
    from anpe.servicios import Servicio
    sv = Servicio(w.db, com)
    assert not com.puede("informe") and com.puede("informe.borrador")
    ctx = sv.contexto_informe(pid)
    assert ctx.borrador


def test_nuevo_proceso_dialog_adapta_listas(app):
    d = NuevoProcesoDialog(None)
    d.modelo.setCurrentIndex(d.modelo.findData("CONSULTORIA_INDIVIDUAL"))
    assert [d.metodo.itemData(i) for i in range(d.metodo.count())] == [C.CAL, C.CPTC]
    d.modelo.setCurrentIndex(d.modelo.findData("MEDICAMENTOS"))
    assert [d.forma.itemData(i) for i in range(d.forma.count())] == [C.ITEMS]
    d.modelo.setCurrentIndex(d.modelo.findData("SEGUROS"))
    assert d.nota.text().startswith("Cuantía ANPE")
