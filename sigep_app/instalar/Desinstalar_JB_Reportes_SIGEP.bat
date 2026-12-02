@echo off
setlocal EnableExtensions
if not "%JB_UT%"=="1" (
  copy /y "%~f0" "%TEMP%\jb_desinstalar.bat" >nul
  set "JB_UT=1"
  start "Desinstalar JB Reportes SIGEP" /wait cmd /c "%TEMP%\jb_desinstalar.bat"
  exit /b 0
)
title Desinstalar JB Reportes SIGEP
set "BASE=%LOCALAPPDATA%\JBReportesSIGEP"
echo Desinstalando JB Reportes SIGEP...
powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-Process | Where-Object { $_.Path -and $_.Path -like '%BASE%*' } | Stop-Process -Force -ErrorAction SilentlyContinue"
ping -n 3 127.0.0.1 >nul
powershell -NoProfile -ExecutionPolicy Bypass -Command "foreach($d in @([Environment]::GetFolderPath('Desktop'),[Environment]::GetFolderPath('Programs'),[Environment]::GetFolderPath('CommonDesktopDirectory'))){ Remove-Item (Join-Path $d 'JB Reportes SIGEP.lnk') -Force -ErrorAction SilentlyContinue }"
reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\JBReportesSIGEP" /f >nul 2>&1
cd /d "%TEMP%"
rmdir /s /q "%BASE%" >nul 2>&1
if defined JB_SILENT goto :fin
choice /c SN /d N /t 20 /m "Borrar tambien sus datos (base de datos, respaldos y licencia). S=Si, N=No"
if errorlevel 2 goto :fin
rmdir /s /q "%APPDATA%\JBReportesSIGEP" >nul 2>&1
:fin
echo.
echo JB Reportes SIGEP fue desinstalado.
if not defined JB_SILENT pause
exit /b 0
