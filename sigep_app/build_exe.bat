@echo off
REM ============================================================================
REM  SIGEP Consolida - genera el ejecutable independiente para Windows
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
pyinstaller --noconfirm --clean SigepConsolida.spec || goto :error
echo.
echo  Listo: dist\SigepConsolida\SigepConsolida.exe
echo  (copie la carpeta dist\SigepConsolida completa; no requiere instalar nada mas)
goto :eof
:error
echo.
echo  ERROR durante la compilacion.
exit /b 1
