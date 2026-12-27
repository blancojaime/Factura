# Emisor de licencias: UN SOLO archivo .exe (más fácil de copiar y usar). Incluye la clave pública de SIIM 2026 para verificar que su clave coincide.
import os
datas = []
if os.path.exists("siim/resources/license_pub.pem"):
    datas.append(("siim/resources/license_pub.pem", "siim/resources"))
a = Analysis(["emisor_licencias.py"], pathex=["."], datas=datas,
             excludes=["tkinter", "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.Qt3DCore", "PySide6.QtQuick", "PySide6.QtQml", "PySide6.QtMultimedia", "reportlab", "openpyxl", "matplotlib"])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name="SIIM2026_Emisor_Licencias", console=False, icon="siim/resources/icon.ico", upx=False)
