; Instalador de Windows (64 bits, sin privilegios de administrador) - se compila con: makensis EvaluadorANPE.nsi
; Instala Python 3.12 embebido en la carpeta de la aplicación + dependencias SIN conexión a Internet.
Unicode true
!define NOMBRE   "Evaluador ANPE"
!define VERSION  "1.0.0"
!define CLAVE    "EvaluadorANPE"
!define UNINST   "Software\Microsoft\Windows\CurrentVersion\Uninstall\${CLAVE}"
!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "x64.nsh"

Name "${NOMBRE} ${VERSION}"
OutFile "dist\EvaluadorANPE-Setup-${VERSION}.exe"
InstallDir "$LOCALAPPDATA\Programs\${CLAVE}"
RequestExecutionLevel user
SetCompressor /SOLID lzma
SetCompressorDictSize 64
BrandingText "${NOMBRE} ${VERSION} - D.S. N° 0181 (NB-SABS)"
Icon "icono.ico"
UninstallIcon "icono.ico"
VIProductVersion "1.0.0.0"
VIAddVersionKey /LANG=3082 "ProductName" "${NOMBRE}"
VIAddVersionKey /LANG=3082 "FileDescription" "Instalador de ${NOMBRE}"
VIAddVersionKey /LANG=3082 "FileVersion" "${VERSION}"

!define MUI_ICON "icono.ico"
!define MUI_ABORTWARNING
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_FUNCTION LanzarApp
!define MUI_FINISHPAGE_RUN_TEXT "Iniciar ${NOMBRE} ahora"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "LICENCIA_Y_AVISO.txt"
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Spanish"

Function LanzarApp
  SetOutPath "$INSTDIR\app"
  Exec '"$INSTDIR\python\pythonw.exe" "$INSTDIR\app\main.py"'
FunctionEnd

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "Este programa requiere Windows de 64 bits (Windows 10 u 11)."
    Abort
  ${EndIf}
FunctionEnd

Section "Instalar"
  SetOutPath "$INSTDIR"
  DetailPrint "Preparando carpeta de instalación..."
  RMDir /r "$INSTDIR\app"            ; actualización limpia (no toca Python ni sus datos de usuario)
  RMDir /r "$INSTDIR\payload"

  DetailPrint "Copiando la aplicación..."
  SetOutPath "$INSTDIR\app"
  File /r "stage\app\*.*"
  SetOutPath "$INSTDIR\payload"
  File "payload\python-installer.exe"
  File "payload\vc_redist.x64.exe"
  SetOutPath "$INSTDIR\payload\wheels"
  File "payload\wheels\*.whl"

  ; --- 1. Runtime de Visual C++ (lo exige Qt). Requiere permiso de administrador SOLO si falta.
  SetRegView 64
  ReadRegDWORD $0 HKLM "SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64" "Installed"
  ${If} $0 != 1
    DetailPrint "Instalando Microsoft Visual C++ Runtime (solicitará permiso de administrador)..."
    ExecShellWait "runas" "$INSTDIR\payload\vc_redist.x64.exe" "/install /quiet /norestart" SW_HIDE
    ReadRegDWORD $0 HKLM "SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64" "Installed"
    ${If} $0 != 1
      MessageBox MB_ICONEXCLAMATION "No se pudo instalar Microsoft Visual C++ Runtime. Pida a TI instalar 'vc_redist.x64.exe' (carpeta payload) con permisos de administrador."
    ${EndIf}
  ${EndIf}

  ; --- 2. Python 3.12 privado (no altera el Python del equipo ni el PATH)
  DetailPrint "Instalando Python 3.12 (componente privado)..."
  nsExec::ExecToLog '"$INSTDIR\payload\python-installer.exe" /quiet InstallAllUsers=0 TargetDir="$INSTDIR\python" Include_launcher=0 Include_test=0 Include_doc=0 Include_tcltk=0 Include_dev=0 Include_pip=1 Shortcuts=0 PrependPath=0 AssociateFiles=0'
  Pop $0
  ${If} $0 != 0
  ${AndIf} $0 != 3010
    MessageBox MB_ICONSTOP "Falló la instalación de Python (código $0). Consulte el Manual, sección Solución de problemas."
    Abort
  ${EndIf}

  ; --- 3. Dependencias desde el paquete local (sin Internet)
  DetailPrint "Instalando dependencias (PyQt6, pdfplumber, python-docx, openpyxl...)"
  nsExec::ExecToLog '"$INSTDIR\python\python.exe" -m pip install --no-index --find-links="$INSTDIR\payload\wheels" --no-warn-script-location -r "$INSTDIR\app\requirements-runtime.txt"'
  Pop $0
  ${If} $0 != 0
    MessageBox MB_ICONSTOP "Falló la instalación de dependencias (código $0)."
    Abort
  ${EndIf}

  ; --- 4. Autodiagnóstico (cifrado, PDF, motor de reglas, Word y Excel)
  DetailPrint "Ejecutando autodiagnóstico..."
  SetOutPath "$TEMP"
  nsExec::ExecToLog '"$INSTDIR\python\python.exe" "$INSTDIR\app\main.py" --selftest'
  Pop $0
  ${If} $0 != 0
    MessageBox MB_ICONEXCLAMATION "El autodiagnóstico reportó un problema (código $0). La aplicación quedó instalada, pero revise el Manual (Solución de problemas)."
  ${EndIf}

  ; --- 5. Accesos directos y registro de desinstalación
  SetOutPath "$INSTDIR\app"
  CreateDirectory "$SMPROGRAMS\${NOMBRE}"
  CreateShortcut "$SMPROGRAMS\${NOMBRE}\${NOMBRE}.lnk" "$INSTDIR\python\pythonw.exe" '"$INSTDIR\app\main.py"' "$INSTDIR\icono.ico"
  CreateShortcut "$SMPROGRAMS\${NOMBRE}\Manual de implantación y pruebas.lnk" "$INSTDIR\app\docs\Manual_Implantacion_y_Pruebas.pdf"
  CreateShortcut "$SMPROGRAMS\${NOMBRE}\Desinstalar.lnk" "$INSTDIR\Desinstalar.exe"
  CreateShortcut "$DESKTOP\${NOMBRE}.lnk" "$INSTDIR\python\pythonw.exe" '"$INSTDIR\app\main.py"' "$INSTDIR\icono.ico"
  File "/oname=$INSTDIR\icono.ico" "icono.ico"
  WriteUninstaller "$INSTDIR\Desinstalar.exe"
  WriteRegStr HKCU "${UNINST}" "DisplayName" "${NOMBRE}"
  WriteRegStr HKCU "${UNINST}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${UNINST}" "Publisher" "Evaluador ANPE"
  WriteRegStr HKCU "${UNINST}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNINST}" "DisplayIcon" "$INSTDIR\icono.ico"
  WriteRegStr HKCU "${UNINST}" "UninstallString" '"$INSTDIR\Desinstalar.exe"'
  WriteRegDWORD HKCU "${UNINST}" "NoModify" 1
  WriteRegDWORD HKCU "${UNINST}" "NoRepair" 1

  ; --- 6. Limpieza de los instaladores temporales (ahorra ~250 MB)
  DetailPrint "Limpiando archivos temporales de instalación..."
  RMDir /r "$INSTDIR\payload"
  DetailPrint "Instalación terminada."
SectionEnd

Section "Uninstall"
  Delete "$DESKTOP\${NOMBRE}.lnk"
  RMDir /r "$SMPROGRAMS\${NOMBRE}"
  RMDir /r "$INSTDIR\app"
  RMDir /r "$INSTDIR\python"
  RMDir /r "$INSTDIR\payload"
  Delete "$INSTDIR\icono.ico"
  Delete "$INSTDIR\Desinstalar.exe"
  RMDir "$INSTDIR"
  DeleteRegKey HKCU "${UNINST}"
  MessageBox MB_ICONINFORMATION "${NOMBRE} fue desinstalado.$\r$\n$\r$\nSUS BASES DE DATOS (.anpedb), informes y bitácora NO se eliminaron (carpeta %APPDATA%\EvaluadorANPE o donde las haya guardado)."
SectionEnd
