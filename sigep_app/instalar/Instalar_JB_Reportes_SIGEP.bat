@echo off
setlocal EnableExtensions
title Instalador JB Reportes SIGEP
echo ============================================================
echo   Instalador JB Reportes SIGEP  (necesita internet unos minutos)
echo ============================================================
set "BASE=%LOCALAPPDATA%\JBReportesSIGEP"
set "APP=%BASE%\app"
set "VENV=%BASE%\venv"
set "ZIP=https://github.com/blancojaime/Factura/archive/refs/heads/claude/laughing-hawking-alkk7l.zip"
set "PYURL=https://www.python.org/ftp/python/3.12.8/python-3.12.8-amd64.exe"
if not exist "%BASE%" mkdir "%BASE%"
echo Cerrando JB Reportes SIGEP si esta abierto...
powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-Process | Where-Object { $_.Path -and $_.Path -like '%BASE%*' } | Stop-Process -Force -ErrorAction SilentlyContinue"
timeout /t 2 /nobreak >nul

echo.
echo [1/5] Buscando Python 3.12...
set "PY="
py -3.12 -c "import tkinter" >nul 2>&1 && set "PY=py -3.12"
if not defined PY (
  if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
)
if not defined PY (
  echo     Python no encontrado. Descargando e instalando Python 3.12 ^(unos 25 MB^)...
  powershell -NoProfile -ExecutionPolicy Bypass -Command "[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -UseBasicParsing '%PYURL%' -OutFile '%BASE%\python_setup.exe'"
  if not exist "%BASE%\python_setup.exe" goto :error
  "%BASE%\python_setup.exe" /quiet InstallAllUsers=0 PrependPath=0 Include_tcltk=1 Include_launcher=0 Include_test=0
  del "%BASE%\python_setup.exe" >nul 2>&1
  if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
)
if not defined PY goto :error
echo     OK

echo.
echo [2/5] Descargando JB Reportes SIGEP...
powershell -NoProfile -ExecutionPolicy Bypass -Command "[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -UseBasicParsing '%ZIP%' -OutFile '%BASE%\app.zip'"
if not exist "%BASE%\app.zip" goto :error
if exist "%BASE%\tmp" rmdir /s /q "%BASE%\tmp"
powershell -NoProfile -ExecutionPolicy Bypass -Command "Expand-Archive -Force '%BASE%\app.zip' '%BASE%\tmp'"
if exist "%APP%" rmdir /s /q "%APP%"
if exist "%APP%" ( echo *** No se pudo reemplazar la carpeta anterior. Cierre JB Reportes SIGEP y reintente. & goto :error )
for /d %%D in ("%BASE%\tmp\*") do xcopy /e /i /y /q "%%D\sigep_app" "%APP%" >nul
rmdir /s /q "%BASE%\tmp" >nul 2>&1
del "%BASE%\app.zip" >nul 2>&1
if not exist "%APP%\main.py" goto :error
echo     OK

echo.
echo [3/5] Preparando entorno e instalando componentes (varios minutos)...
if not exist "%VENV%\Scripts\python.exe" %PY% -m venv "%VENV%"
if not exist "%VENV%\Scripts\python.exe" goto :error
"%VENV%\Scripts\python.exe" -m pip install --upgrade pip -q
"%VENV%\Scripts\python.exe" -m pip install -r "%APP%\requirements.txt" -q
if errorlevel 1 goto :error
echo     OK

echo.
echo [4/5] Comprobando la instalacion...
"%VENV%\Scripts\python.exe" "%APP%\main.py" --selftest
if errorlevel 1 goto :error
echo     OK

echo.
echo [5/5] Creando accesos directos...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$s=New-Object -ComObject WScript.Shell; foreach($d in @([Environment]::GetFolderPath('Desktop'),[Environment]::GetFolderPath('Programs'))){ $l=$s.CreateShortcut((Join-Path $d 'JB Reportes SIGEP.lnk')); $l.TargetPath='%VENV%\Scripts\pythonw.exe'; $l.Arguments='\"%APP%\main.py\"'; $l.WorkingDirectory='%APP%'; $l.IconLocation='%APP%\assets\jb_icon.ico'; $l.Save() }"
echo.
echo ============================================================
echo   INSTALACION TERMINADA. Abra "JB Reportes SIGEP" desde el Escritorio.
echo   Archivos de ejemplo: %APP%\ejemplos
echo ============================================================
start "" "%VENV%\Scripts\pythonw.exe" "%APP%\main.py"
pause
exit /b 0

:error
echo.
echo *** ERROR: no se pudo completar la instalacion. Verifique su conexion a internet y vuelva a ejecutar este archivo.
pause
exit /b 1
