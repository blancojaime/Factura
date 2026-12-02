; Instalador de JB Reportes SIGEP  ·  compilar con Inno Setup 6:  iscc installer\JBReportesSIGEP.iss
; Requiere haber generado antes dist\JBReportesSIGEP (pyinstaller --noconfirm --clean JBReportesSIGEP.spec)
#define AppName "JB Reportes SIGEP"
#define AppExe  "JBReportesSIGEP.exe"
#ifndef AppVersion
  #define AppVersion "1.1.0"
#endif

[Setup]
AppId={{6B1F2D4E-7A3C-4C58-9E21-5167E0C0DE01}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=JB Consultor Administrativo Financiero
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
OutputDir=Output
OutputBaseFilename=JBReportesSIGEP_Setup_{#AppVersion}
SetupIconFile=..\assets\jb_icon.ico
UninstallDisplayIcon={app}\{#AppExe}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog
CloseApplications=yes

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear un acceso directo en el &Escritorio"; GroupDescription: "Accesos directos:"

[Files]
Source: "..\dist\JBReportesSIGEP\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\ejemplos\*"; DestDir: "{app}\ejemplos"; Flags: ignoreversion recursesubdirs
Source: "..\docs\Manual_JB_Reportes_SIGEP.pdf"; DestDir: "{app}\manual"; Flags: ignoreversion
Source: "..\docs\Manual_JB_Reportes_SIGEP.docx"; DestDir: "{app}\manual"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"; IconFilename: "{app}\{#AppExe}"
Name: "{group}\Manual de usuario (PDF)"; Filename: "{app}\manual\Manual_JB_Reportes_SIGEP.pdf"
Name: "{group}\Archivos de ejemplo"; Filename: "{app}\ejemplos"
Name: "{group}\Desinstalar {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "Abrir {#AppName}"; Flags: nowait postinstall skipifsilent

; Los datos del usuario (base de datos, respaldos, licencia) están en %APPDATA%\JBReportesSIGEP y se CONSERVAN al desinstalar.
