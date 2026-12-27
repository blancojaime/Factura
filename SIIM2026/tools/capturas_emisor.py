"""Capturas del Emisor de Licencias y de la activación en SIIM 2026 (datos ficticios). Uso: python tools/capturas_emisor.py <salida>"""
import os, sys, tempfile
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["SIIM_VENDOR_DIR"] = tempfile.mkdtemp()
os.environ["SIIM_HOME"] = tempfile.mkdtemp()
from PySide6.QtWidgets import QApplication
import licenciador.app as A
from licenciador import core

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
app = QApplication([]); app.setStyleSheet(A.QSS)
A.msg = lambda *a, **k: None
w = A.Ventana(); w.resize(980, 700); w.show()
shot = lambda n: (app.processEvents(), w.grab().save(str(out / f"{n}.png")))
shot("emisor_sin_clave")
w.priv = core.generate_new(); w.pintar_clave(); shot("emisor_clave_incorrecta")
if os.environ.get("SIIM_REAL_KEY"):
    w.priv = core.import_private(os.environ["SIIM_REAL_KEY"]); w.pintar_clave()
w.tabs.setCurrentIndex(0); w.codigo.setText("21D9-8F59-6D4F-2152"); w.cliente.setText("GAM de Ejemplo"); shot("emisor_emitir")
w.emitir(); shot("emisor_emitida")
core.emitir(w.priv, "A1B2-C3D4-E5F6-0718", "GAM Segundo Municipio", vence="2027-12-31"); w.cargar_historial()
w.tabs.setCurrentIndex(1); shot("emisor_historial")
w.tabs.setCurrentIndex(3); shot("emisor_clave")
print("ok"); sys.stdout.flush(); os._exit(0)
