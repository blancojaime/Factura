@echo off
setlocal EnableExtensions
title Instalador JB Reportes SIGEP
echo ============================================================
echo   Instalador JB Reportes SIGEP v1.1.0  (requiere internet unos minutos)
echo ============================================================
set "VER=1.1.0"
set "BASE=%LOCALAPPDATA%\JBReportesSIGEP"
set "APP=%BASE%\app"
set "VENV=%BASE%\venv"
set "SRC=%~dp0app_src"
set "ZIP=https://github.com/blancojaime/Factura/archive/refs/heads/claude/laughing-hawking-alkk7l.zip"
set "PYURL=https://www.python.org/ftp/python/3.12.8/python-3.12.8-amd64.exe"
if not exist "%BASE%" mkdir "%BASE%"

echo.
echo [1/6] Cerrando JB Reportes SIGEP si esta abierto...
powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-Process | Where-Object { $_.Path -and $_.Path -like '%BASE%*' } | Stop-Process -Force -ErrorAction SilentlyContinue"
timeout /t 2 /nobreak >nul

echo [2/6] Buscando Python 3.12...
set "PY="
py -3.12 -c "import tkinter" >nul 2>&1 && set "PY=py -3.12"
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PY (
  echo     Instalando Python 3.12 - unos 25 MB...
  powershell -NoProfile -ExecutionPolicy Bypass -Command "[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -UseBasicParsing '%PYURL%' -OutFile '%BASE%\python_setup.exe'"
  if not exist "%BASE%\python_setup.exe" goto :error
  "%BASE%\python_setup.exe" /quiet InstallAllUsers=0 PrependPath=0 Include_tcltk=1 Include_launcher=0 Include_test=0
  del "%BASE%\python_setup.exe" >nul 2>&1
  if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
)
if not defined PY goto :error

echo [3/6] Obteniendo el programa...
if exist "%APP%" rmdir /s /q "%APP%"
if exist "%APP%" goto :locked
if exist "%SRC%\main.py" goto :local
powershell -NoProfile -ExecutionPolicy Bypass -Command "[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -UseBasicParsing '%ZIP%' -OutFile '%BASE%\app.zip'"
if not exist "%BASE%\app.zip" goto :error
if exist "%BASE%\tmp" rmdir /s /q "%BASE%\tmp"
powershell -NoProfile -ExecutionPolicy Bypass -Command "Expand-Archive -Force '%BASE%\app.zip' '%BASE%\tmp'"
for /d %%D in ("%BASE%\tmp\*") do xcopy /e /i /y /q "%%D\sigep_app" "%APP%" >nul
rmdir /s /q "%BASE%\tmp" >nul 2>&1
del "%BASE%\app.zip" >nul 2>&1
goto :copied
:local
xcopy /e /i /y /q "%SRC%" "%APP%" >nul
:copied
if not exist "%APP%\main.py" goto :error

echo [4/6] Instalando componentes - varios minutos...
if not exist "%VENV%\Scripts\python.exe" %PY% -m venv "%VENV%"
if not exist "%VENV%\Scripts\python.exe" goto :error
"%VENV%\Scripts\python.exe" -m pip install --upgrade pip -q
"%VENV%\Scripts\python.exe" -m pip install -r "%APP%\requirements.txt" -q
if errorlevel 1 goto :error
"%VENV%\Scripts\python.exe" "%APP%\main.py" --selftest
if errorlevel 1 goto :error

echo [5/6] Creando accesos directos...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$s=New-Object -ComObject WScript.Shell; foreach($d in @([Environment]::GetFolderPath('Desktop'),[Environment]::GetFolderPath('Programs'))){ $l=$s.CreateShortcut((Join-Path $d 'JB Reportes SIGEP.lnk')); $l.TargetPath='%VENV%\Scripts\pythonw.exe'; $l.Arguments='\"%APP%\main.py\"'; $l.WorkingDirectory='%APP%'; $l.IconLocation='%APP%\assets\jb_icon.ico'; $l.Save() }"

echo [6/6] Registrando en Programas y caracteristicas de Windows...
set "UKEY=HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\JBReportesSIGEP"
reg add "%UKEY%" /v DisplayName /t REG_SZ /d "JB Reportes SIGEP" /f >nul
reg add "%UKEY%" /v DisplayVersion /t REG_SZ /d "%VER%" /f >nul
reg add "%UKEY%" /v Publisher /t REG_SZ /d "JB Consultor Administrativo Financiero" /f >nul
reg add "%UKEY%" /v DisplayIcon /t REG_SZ /d "%APP%\assets\jb_icon.ico" /f >nul
reg add "%UKEY%" /v InstallLocation /t REG_SZ /d "%BASE%" /f >nul
reg add "%UKEY%" /v UninstallString /t REG_SZ /d "\"%APP%\instalar\Desinstalar_JB_Reportes_SIGEP.bat\"" /f >nul
reg add "%UKEY%" /v NoModify /t REG_DWORD /d 1 /f >nul
reg add "%UKEY%" /v NoRepair /t REG_DWORD /d 1 /f >nul
echo.
echo ============================================================
echo   INSTALACION TERMINADA. Abra JB Reportes SIGEP desde el Escritorio.
echo   Para desinstalar: Configuracion de Windows - Aplicaciones - JB Reportes SIGEP.
echo   Ejemplos: %APP%\ejemplos      Manual: %APP%\docs
echo ============================================================
if not defined JB_SILENT start "" "%VENV%\Scripts\pythonw.exe" "%APP%\main.py"
if not defined JB_SILENT pause
exit /b 0

:locked
echo *** No se pudo reemplazar la carpeta anterior. Cierre JB Reportes SIGEP y reintente.
goto :error
:error
echo.
echo *** ERROR: no se pudo completar la instalacion. Revise su internet y vuelva a ejecutar este archivo.
if not defined JB_SILENT pause
exit /b 1
