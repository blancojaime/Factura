"""Captura de la pantalla 'Restaurar SIIM antiguo' con el resultado de una migración (sólo cifras). Uso: SIIM_ZIP=<respaldo.zip> python tools/capturas_migracion.py <salida>"""
import os, sys, tempfile
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["SIIM_HOME"] = tempfile.mkdtemp()
from PySide6.QtWidgets import QApplication, QTabWidget
from siim.core import license as Lic, security, seed
from siim.core.db import Database
from siim.core.paths import db_path
from siim.services import migracion
from siim.services.base import Ctx
from siim.ui import theme
from siim.ui.main_window import AppState, MainWindow

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
app = QApplication([]); app.setStyleSheet(theme.QSS)
db = Database(db_path()); seed.seed_base(db)
security.create_user(db, "admin", "Administrador", "ADMINISTRADOR", "Clave2026x")
ctx = Ctx(db, security.login(db, "admin", "Clave2026x"))
r = migracion.restaurar_siim_antiguo(ctx, os.environ["SIIM_ZIP"])
st = AppState(db, ctx.session, Lic.LicenseManager(db))
w = MainWindow(st); w.resize(1360, 820); w.show()
for i in range(w.nav.count()):
    if w.nav.item(i).text().startswith("Utilitarios"):
        w.nav.setCurrentRow(i)
u = w.stack.currentWidget(); tabs = u.findChild(QTabWidget)
lines = ["MIGRACIÓN TERMINADA", "", "Resumen:"] + [f"  {k}: {v}" for k, v in r["resumen"].items()] + ["", "Avisos:"] + [f"  • {a}" for a in r["avisos"]] + ["", "Supuestos de traducción de códigos:"] + [f"  • {a}" for a in r["supuestos"][:3]] + ["  …"]
u.m_txt.setPlainText("\n".join(lines))
for k in range(tabs.count()):
    if tabs.tabText(k).startswith("Restaurar"):
        tabs.setCurrentIndex(k)
app.processEvents(); w.grab().save(str(out / "migracion_resultado.png"))
for i in range(w.nav.count()):
    if w.nav.item(i).text().startswith("Inicio"):
        w.nav.setCurrentRow(i)
app.processEvents(); w.grab().save(str(out / "migracion_inicio.png"))
print("ok"); sys.stdout.flush(); os._exit(0)
