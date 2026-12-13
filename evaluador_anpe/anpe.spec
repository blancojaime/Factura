# -*- mode: python ; coding: utf-8 -*-
# Empaquetado: pyinstaller anpe.spec   (ver build_exe.bat)
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, collect_submodules

datas = [("anpe/db/schema.sql", "anpe/db")]
datas += collect_data_files("pdfminer")          # tablas CMap de pdfminer.six (lectura de PDF)
datas += collect_data_files("docx")              # plantilla base de python-docx
datas += collect_data_files("pypdfium2")
datas += collect_data_files("pypdfium2_raw")
binaries = collect_dynamic_libs("pypdfium2_raw")  # pdfium.dll (render para OCR)
hidden = collect_submodules("pdfminer") + collect_submodules("pdfplumber") + ["pytesseract", "PIL", "openpyxl.cell._writer"]

a = Analysis(["main.py"], pathex=["."], binaries=binaries, datas=datas, hiddenimports=hidden,
             excludes=["tkinter", "matplotlib", "numpy.tests", "PyQt6.QtWebEngineCore", "PyQt6.QtQml", "PyQt6.QtQuick"])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="EvaluadorANPE", console=False, icon=None)
coll = COLLECT(exe, a.binaries, a.datas, name="EvaluadorANPE")
