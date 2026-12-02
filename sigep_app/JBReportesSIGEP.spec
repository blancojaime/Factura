# -*- mode: python ; coding: utf-8 -*-
# Compilación:  pyinstaller --noconfirm --clean JBReportesSIGEP.spec
from PyInstaller.utils.hooks import collect_all, collect_data_files

datas = [("app/database/schema.sql", "app/database"), ("assets/jb_icon.ico", "assets"), ("assets/jb_icon.png", "assets")]
binaries, hiddenimports = [], ["xlrd", "PIL._tkinter_finder", "cryptography"]
# paquetes con archivos de datos o binarios que PyInstaller no detecta solo
for pkg in ("customtkinter", "tkinterdnd2", "pdfminer", "pypdfium2", "docx", "reportlab", "xlsxwriter"):
    try:
        d, b, h = collect_all(pkg)
        datas += d; binaries += b; hiddenimports += h
    except Exception:
        pass
datas += collect_data_files("matplotlib")

a = Analysis(["main.py"], pathex=["."], binaries=binaries, datas=datas, hiddenimports=hiddenimports,
             excludes=["pytest", "IPython", "notebook", "scipy", "PyQt5", "PyQt6", "PySide6", "onnxruntime", "pymupdf4llm", "pymupdf_layout", "pymupdf.layout",
                       "matplotlib.tests", "pandas.tests", "numpy.tests", "tkinter.test", "unittest", "pydoc"], noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="JBReportesSIGEP", console=False, icon="assets/jb_icon.ico")
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="JBReportesSIGEP")
