@echo off
REM ============================================================================
REM  JB Reportes SIGEP - genera el ejecutable independiente para Windows
REM  Requisitos: Python 3.12+ (64 bits) instalado y en el PATH.
REM ============================================================================
setlocal
cd /d "%~dp0"
if not exist .venv (
    py -3.12 -m venv .venv || python -m venv .venv
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements-dev.txt || goto :error
python -m pytest -q || goto :error
pyinstaller --noconfirm --clean JBReportesSIGEP.spec || goto :error
echo.
echo  Listo: dist\JBReportesSIGEP\JBReportesSIGEP.exe
echo  (copie la carpeta dist\JBReportesSIGEP completa; no requiere instalar nada mas)
goto :eof
:error
echo.
echo  ERROR durante la compilacion.
exit /b 1

REM  Instalador (requiere Inno Setup 6):  iscc installer\JBReportesSIGEP.iss  ->  installer\Output\JBReportesSIGEP_Setup.exe
