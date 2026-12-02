# -*- mode: python ; coding: utf-8 -*-
# Compilación:  pyinstaller --noconfirm --clean SigepConsolida.spec
from PyInstaller.utils.hooks import collect_all, collect_data_files

datas = [("app/database/schema.sql", "app/database")]
binaries, hiddenimports = [], ["xlrd", "PIL._tkinter_finder"]
# paquetes con archivos de datos o binarios que PyInstaller no detecta solo
for pkg in ("customtkinter", "tkinterdnd2", "pdfminer", "pypdfium2", "pymupdf", "docx", "reportlab", "xlsxwriter"):
    try:
        d, b, h = collect_all(pkg)
        datas += d; binaries += b; hiddenimports += h
    except Exception:
        pass
datas += collect_data_files("matplotlib")

a = Analysis(["main.py"], pathex=["."], binaries=binaries, datas=datas, hiddenimports=hiddenimports,
             excludes=["pytest", "IPython", "notebook", "scipy", "PyQt5", "PyQt6", "PySide6"], noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="SigepConsolida", console=False, icon=None)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="SigepConsolida")
