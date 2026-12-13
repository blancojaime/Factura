@echo off
REM ============================================================
REM  Empaqueta el Evaluador ANPE como ejecutable de Windows.
REM  Requisitos: Python 3.11+ (64 bits) en el PATH.
REM  Resultado:  dist\EvaluadorANPE\EvaluadorANPE.exe
REM ============================================================
setlocal
cd /d "%~dp0"
if not exist .venv ( python -m venv .venv || goto :error )
call .venv\Scripts\activate.bat || goto :error
python -m pip install --upgrade pip || goto :error
pip install -r requirements.txt || goto :error
echo.
echo === Ejecutando pruebas ===
python -m pytest -q || goto :error
echo.
echo === Generando ejecutable ===
pyinstaller --noconfirm --clean anpe.spec || goto :error
echo.
echo === Autodiagnostico del ejecutable ===
if exist autodiagnostico.txt del autodiagnostico.txt
start /wait "" "dist\EvaluadorANPE\EvaluadorANPE.exe" --selftest
type autodiagnostico.txt
findstr /C:"OK" autodiagnostico.txt >nul || goto :error
echo.
echo Listo: dist\EvaluadorANPE\EvaluadorANPE.exe
echo Para OCR instale Tesseract-OCR (https://github.com/UB-Mannheim/tesseract/wiki) con el idioma "Spanish".
exit /b 0
:error
echo.
echo *** ERROR en el empaquetado ***
exit /b 1
