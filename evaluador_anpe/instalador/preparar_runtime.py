"""Arma stage/python: Python embebible + dependencias (ruedas descomprimidas) y poda de Qt no usado.
Uso: python preparar_runtime.py   (se invoca desde construir_instalador.sh)"""
import shutil
import sys
import zipfile
from pathlib import Path

import pefile

AQUI = Path(__file__).resolve().parent
DEST = AQUI / "stage" / "python"
SP = DEST / "Lib" / "site-packages"
QT_DLL_OK = {"Qt6Core", "Qt6Gui", "Qt6Widgets", "Qt6PrintSupport", "Qt6Svg", "Qt6Network", "Qt6OpenGL", "Qt6OpenGLWidgets", "Qt6DBus"}
PYD_OK = {"QtCore", "QtGui", "QtWidgets", "QtPrintSupport", "QtSvg", "QtNetwork", "QtOpenGL", "QtOpenGLWidgets", "QtDBus"}
PLUGINS_OK = {"platforms", "styles", "imageformats", "iconengines", "generic", "platforminputcontexts", "tls", "networkinformation"}

shutil.rmtree(DEST, ignore_errors=True)
SP.mkdir(parents=True)
zipfile.ZipFile(AQUI / "payload" / "python-embed.zip").extractall(DEST)
for w in sorted((AQUI / "payload" / "wheels").glob("*.whl")):
    zipfile.ZipFile(w).extractall(SP)
(DEST / "python312._pth").write_text("python312.zip\n.\nLib\\site-packages\n..\\app\nimport site\n", encoding="ascii")

qt = SP / "PyQt6" / "Qt6"
for f in (qt / "bin").glob("*"):
    if f.suffix.lower() == ".dll" and f.stem.startswith("Qt6") and f.stem not in QT_DLL_OK:
        f.unlink()
    elif f.name.lower() == "opengl32sw.dll":
        f.unlink()
for d in ("translations", "qml", "qsci", "metatypes", "resources"):
    shutil.rmtree(qt / d, ignore_errors=True)
for d in (qt / "plugins").iterdir():
    if d.name not in PLUGINS_OK:
        shutil.rmtree(d, ignore_errors=True)
for f in (SP / "PyQt6").glob("*.pyd"):
    if f.name.split(".")[0] not in PYD_OK | {"sip"}:
        f.unlink()
for f in (SP / "PyQt6").glob("*.pyi"):
    f.unlink()
shutil.rmtree(SP / "PyQt6" / "bindings", ignore_errors=True)

assert list((SP / "PyQt6").glob("sip*.pyd")), "falta PyQt6.sip"
for m in ("QtCore", "QtGui", "QtWidgets"):
    assert (SP / "PyQt6" / f"{m}.pyd").exists(), m
# comprobación: toda DLL/PYD de Qt importa solo DLL presentes (o del sistema)
presentes = {p.name.lower() for p in SP.rglob("*") if p.suffix.lower() in (".dll", ".pyd")} | {p.name.lower() for p in DEST.glob("*.dll")}
falta = {}
for p in list((SP / "PyQt6").rglob("*.dll")) + list((SP / "PyQt6").glob("*.pyd")):
    pe = pefile.PE(str(p), fast_load=True)
    pe.parse_data_directories([pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"]])
    for imp in getattr(pe, "DIRECTORY_ENTRY_IMPORT", []):
        n = imp.dll.decode().lower()
        if (n.startswith("qt6") or n.startswith("pyqt6") or n.startswith("python3")) and n not in presentes:
            falta.setdefault(p.name, set()).add(n)
if falta:
    sys.exit(f"Dependencias Qt faltantes tras la poda: {falta}")
mb = sum(f.stat().st_size for f in DEST.rglob("*") if f.is_file()) / 1e6
print(f"stage/python listo ({mb:.0f} MB sin comprimir); dependencias Qt verificadas")
