"""Genera las capturas de pantalla del manual (docs/img) recorriendo la aplicación real con los datos de ejemplo.
Uso:  QT_QPA_PLATFORM=offscreen python scripts/capturas.py"""
import os
import shutil
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from PyQt6.QtWidgets import QApplication, QMessageBox  # noqa: E402

from anpe import seguridad as S  # noqa: E402
from anpe.db.securedb import SecureDB  # noqa: E402
from anpe.rules import catalogo as C  # noqa: E402
from anpe.ui.app import BitacoraDialog, LoginDialog, MainWindow, NuevoProcesoDialog, UsuariosDialog  # noqa: E402
from anpe.ui.pasos import ActividadDialog  # noqa: E402

IMG = RAIZ / "docs" / "img"
IMG.mkdir(parents=True, exist_ok=True)
EJ = RAIZ / "ejemplos" / "Bienes_CPTC"
app = QApplication([])
app.setStyle("Fusion")
from anpe.ui.comun import ESTILO  # noqa: E402
app.setStyleSheet(ESTILO)
for n in ("information", "warning", "critical"):
    setattr(QMessageBox, n, staticmethod(lambda *a, **k: QMessageBox.StandardButton.Ok))
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes)


def foto(w, nombre, ancho=None):
    if ancho:
        w.resize(ancho, w.height())
    app.processEvents()
    w.grab().save(str(IMG / f"{nombre}.png"))


tmp = Path(tempfile.mkdtemp())
db = SecureDB(tmp / "demo.anpedb", "clave-demo-12345", crear=True)
us = S.Usuarios(db, S.Bitacora(db))
us.crear("admin", "Administrador del Sistema", "ADMIN", "Admin1234", "Administrador")
us.crear("cmamani", "Ing. Carlos Mamani", "RESPONSABLE", "Resp12345", "Responsable de Evaluación")
us.crear("aquispe", "Lic. Ana Quispe", "COMISION", "Comi12345", "Miembro de la Comisión")

foto(LoginDialog(), "login")
foto(NuevoProcesoDialog(None), "nuevo_proceso")
win = MainWindow(db, us, us.autenticar("cmamani", "Resp12345"))
sv = win.sv
pid = sv.crear_proceso({"cuce": "24-0123-00-1234567-1-1", "entidad": "Gobierno Autónomo Municipal de Prueba", "objeto": "Adquisición de equipos de computación",
                        "modelo": "BIENES", "metodo": C.CPTC, "forma_adjudicacion": C.TOTAL, "precio_referencial": 150000, "plazo_referencial": "30 días calendario",
                        "rpa": "Lic. Juan Pérez", "rpa_cargo": "Alcalde Municipal", "cite": "GAMP/EVAL/001/2026", "unidad_solicitante": "Unidad de Sistemas"})
info = sv.cargar_dbc(pid, EJ / "DBC_Bienes_ejemplo.pdf", "no")
sv.aplicar_dbc(pid, info)
for t, f, h, e, o in (("INSPECCION_PREVIA", "05/03/2026", "10:00", "REALIZADA", "Asistieron 2 proponentes; sin observaciones."),
                      ("CONSULTAS_ESCRITAS", "", "", "NO_CORRESPONDE", "No se presentaron consultas escritas."),
                      ("REUNION_ACLARACION", "06/03/2026", "15:00", "REALIZADA", "Se aclaró el plazo de entrega y la garantía del fabricante."),
                      ("ENMIENDAS_APROBACION_DBC", "", "", "NO_CORRESPONDE", "El DBC no fue enmendado.")):
    sv.guardar_actividad(pid, t, f, h, e, o)
res = sv.importar_masivo(pid, [EJ / "propuestas"], ocr="no")
for prop, nom, _ in res:
    sv.guardar_v1(prop, "A-1", firma="ESCANEADA")
    sv.sugerir_tecnica(prop)
    sv.aceptar_sugerencias(prop)
    for r in sv.requisitos(pid):
        e = sv.tecnica(prop).get(r["id"], {})
        if r["tipo"] == "PUNTAJE":
            sv.guardar_tecnica(prop, r["id"], "CUMPLE", r["puntaje_max"] if "COMPUTEC" not in nom else r["puntaje_max"] / 2)
        elif e.get("resultado", "PENDIENTE") == "PENDIENTE":
            sv.guardar_tecnica(prop, r["id"], "CUMPLE")
win.show()
win.cargar_lista(pid)
win.resize(1400, 900)
nombres = ["paso1", "paso2", "paso3", "paso4a", "paso5", "informes"]
win.tabs.setCurrentIndex(0)
win.pasos[0].refrescar()
foto(win, "paso1")
foto(ActividadDialog(win, sv.actividades(pid)[0]), "actividad")
win.tabs.setCurrentIndex(1)
win.pasos[1].refrescar()
foto(win, "paso2")
win.tabs.setCurrentIndex(2)
win.pasos[2].refrescar()
foto(win, "paso3")
win.tabs.setCurrentIndex(3)
win.pasos[3].refrescar()
win.pasos[3].tabs.setCurrentIndex(0)
foto(win, "paso4a")
win.pasos[3].tabs.setCurrentIndex(1)
win.pasos[3].cb_t.setCurrentIndex(1)
win.pasos[3]._cargar_tec()
foto(win, "paso4b")
win.tabs.setCurrentIndex(4)
win.pasos[4].refrescar()
foto(win, "paso5")
win.tabs.setCurrentIndex(5)
win.pasos[5].carpeta.setText(str(tmp / "informes"))
win.pasos[5].refrescar()
docx, xlsx = sv.exportar_informes(pid, tmp / "informes", [("Ing. Carlos Mamani", "Responsable de Evaluación"), ("Lic. Ana Quispe", "Miembro de la Comisión")])
win.recargar_proceso()
win.pasos[5].refrescar()
foto(win, "informes")
adm = MainWindow(db, us, us.autenticar("admin", "Admin1234"))
foto(UsuariosDialog(adm, us, adm.usuario), "usuarios")
foto(BitacoraDialog(adm, S.Bitacora(db)), "bitacora")

# páginas del Word y del Excel
import subprocess  # noqa: E402

import pypdfium2 as pdfium  # noqa: E402
for src, pref, pags in ((docx, "informe_word", (0, 1, 2)), (xlsx, "libro_excel", (0, 1, 2, 3))):
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(tmp / "pdf"), str(src)], capture_output=True, timeout=180)
    pdf = pdfium.PdfDocument(str(tmp / "pdf" / (Path(src).stem + ".pdf")))
    for i in pags:
        if i < len(pdf):
            pdf[i].render(scale=1.4).to_pil().save(IMG / f"{pref}{i + 1}.png")
db.con.close()
shutil.rmtree(tmp, ignore_errors=True)
print("capturas en", IMG, sorted(p.name for p in IMG.iterdir()))
