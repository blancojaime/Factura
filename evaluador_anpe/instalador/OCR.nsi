; Complemento OCR (Tesseract 5 + idioma español) para Evaluador ANPE. Sin administrador, sin Internet.
Unicode true
!define NOMBRE  "Evaluador ANPE - Complemento OCR"
!define VERSION "1.0.0"
!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "x64.nsh"

Name "${NOMBRE} ${VERSION}"
OutFile "dist\EvaluadorANPE-OCR-Setup-${VERSION}.exe"
InstallDir "$LOCALAPPDATA\Programs\EvaluadorANPE"
RequestExecutionLevel user
SetCompressor /SOLID lzma
SetCompressorDictSize 64
Icon "icono.ico"
!define MUI_ICON "icono.ico"
!define MUI_WELCOMEPAGE_TEXT "Este complemento instala el reconocimiento óptico de caracteres (OCR) Tesseract con idioma español, para leer PDF escaneados en Evaluador ANPE.$\r$\n$\r$\nEvaluador ANPE debe estar instalado. Si lo instaló en la carpeta predeterminada, no cambie el destino."
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_LANGUAGE "Spanish"

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "Se requiere Windows de 64 bits."
    Abort
  ${EndIf}
  ReadRegStr $0 HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\EvaluadorANPE" "InstallLocation"
  ${If} $0 != ""
    StrCpy $INSTDIR $0
  ${EndIf}
FunctionEnd

Function .onVerifyInstDir
  IfFileExists "$INSTDIR\app\main.py" +2 0
    Abort
FunctionEnd

Section "Instalar"
  RMDir /r "$INSTDIR\tesseract"
  SetOutPath "$INSTDIR\tesseract"
  File /r "stage\tesseract\*.*"
  DetailPrint "Complemento OCR instalado en $INSTDIR\tesseract"
SectionEnd
