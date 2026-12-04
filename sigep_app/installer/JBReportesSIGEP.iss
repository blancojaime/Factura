; =====================================================================================
;  Instalador de JB Reportes SIGEP  (Inno Setup 6.1+)
;  Es un instalador LIGERO: el programa ya compilado (PyInstaller) se descarga de GitHub en
;  partes, se verifica con SHA-256, se une y se extrae en la carpeta de instalación.
;  parts.inc lo genera el flujo de GitHub Actions (.github/workflows/instalador.yml).
; =====================================================================================
#define AppName "JB Reportes SIGEP"
#define AppExe  "JBReportesSIGEP.exe"
#ifndef AppVersion
  #define AppVersion "1.5.0"
#endif

[Setup]
AppId={{6B1F2D4E-7A3C-4C58-9E21-5167E0C0DE01}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=JB Consultor Administrativo Financiero
VersionInfoVersion={#AppVersion}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
OutputDir=Output
OutputBaseFilename=JB_Reportes_SIGEP_Instalador
SetupIconFile=..\assets\jb_icon.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog
CloseApplications=yes
ExtraDiskSpaceRequired=600000000
DisableWelcomePage=no

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Messages]
spanish.WelcomeLabel2=Este asistente instalará [name/ver] en su equipo.%n%nSe necesita conexión a internet durante la instalación (se descargan unos 150 MB). Después la aplicación funciona sin conexión.%n%nSe recomienda cerrar los demás programas antes de continuar.

[Tasks]
Name: "desktopicon"; Description: "Crear un acceso directo en el &Escritorio"; GroupDescription: "Accesos directos:"

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"; IconFilename: "{app}\{#AppExe}"
Name: "{group}\Manual de usuario (PDF)"; Filename: "{app}\manual\Manual_JB_Reportes_SIGEP.pdf"
Name: "{group}\Manual de activación (PDF)"; Filename: "{app}\manual\Manual_Activacion_JB_Reportes_SIGEP.pdf"
Name: "{group}\Archivos de ejemplo"; Filename: "{app}\ejemplos"
Name: "{group}\Desinstalar {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "Abrir {#AppName}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/F /IM {#AppExe}"; Flags: runhidden; RunOnceId: "CerrarApp"

[UninstallDelete]
Type: filesandordirs; Name: "{app}"
; Los datos del usuario (base de datos, respaldos, licencia) están en %APPDATA%\JBReportesSIGEP y se CONSERVAN al desinstalar.

[Code]
#include "parts.inc"

function OnDownloadProgress(const Url, FileName: String; const Progress, ProgressMax: Int64): Boolean;
begin
  if ProgressMax > 0 then
    WizardForm.StatusLabel.Caption := 'Descargando componentes: ' + IntToStr(Progress div 1048576) + ' de ' + IntToStr(ProgressMax div 1048576) + ' MB';
  Result := True;
end;

procedure CerrarApp;
var Rc: Integer;
begin
  { cierra cualquier copia abierta (aunque esté oculta): bloquea sus archivos y haría fallar la extracción }
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /IM {#AppExe}', '', SW_HIDE, ewWaitUntilTerminated, Rc);
  Sleep(1500);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  CerrarApp;
  Result := '';
end;

function Extraer(Tmp, App: String; var Detalle: String): Boolean;
var Rc: Integer; Log1: String; Texto: AnsiString;
begin
  Log1 := Tmp + '\tar.log';
  Result := Exec(ExpandConstant('{cmd}'), '/C ""' + ExpandConstant('{sys}') + '\tar.exe" -xf "' + Tmp + '\payload.zip" -C "' + App + '" > "' + Log1 + '" 2>&1"',
                 Tmp, SW_HIDE, ewWaitUntilTerminated, Rc) and (Rc = 0);
  if not Result then
  begin
    Texto := '';
    LoadStringFromFile(Log1, Texto);
    Detalle := 'codigo ' + IntToStr(Rc) + ' ' + Copy(String(Texto), 1, 300);
  end;
end;

procedure InstalarComponentes;
var
  I, Rc: Integer;
  Lista, Tmp, App, Detalle: String;
begin
  Tmp := ExpandConstant('{tmp}');
  App := ExpandConstant('{app}');
  Lista := '';
  Log('JB: descargando ' + IntToStr(PartCount) + ' parte(s) desde ' + PayloadUrl);
  for I := 1 to PartCount do
  begin
    WizardForm.StatusLabel.Caption := 'Descargando componentes (parte ' + IntToStr(I) + ' de ' + IntToStr(PartCount) + ')...';
    Log('JB: descargando ' + PartName(I));
    DownloadTemporaryFile(PayloadUrl + '/' + PartName(I), PartName(I), PartSha(I), @OnDownloadProgress);
    if Lista <> '' then Lista := Lista + '+';
    Lista := Lista + '"' + Tmp + '\' + PartName(I) + '"';
  end;
  Log('JB: uniendo partes');
  WizardForm.StatusLabel.Caption := 'Preparando archivos...';
  if (not Exec(ExpandConstant('{cmd}'), '/C copy /b ' + Lista + ' "' + Tmp + '\payload.zip"', Tmp, SW_HIDE, ewWaitUntilTerminated, Rc)) or (Rc <> 0) then
    RaiseException('No se pudieron unir los archivos descargados (codigo ' + IntToStr(Rc) + ').');
  ForceDirectories(App);
  Log('JB: extrayendo en ' + App);
  WizardForm.StatusLabel.Caption := 'Instalando archivos...';
  if not Extraer(Tmp, App, Detalle) then
  begin
    Log('JB: primer intento de extraccion fallo: ' + Detalle);
    CerrarApp;                                   { segundo intento tras cerrar la app y esperar }
    Sleep(2000);
    if not Extraer(Tmp, App, Detalle) then
      RaiseException('No se pudieron extraer los archivos en ' + App + ' (' + Detalle + '). Cierre JB Reportes SIGEP y reintente.');
  end;
  DeleteFile(Tmp + '\payload.zip');
  Log('JB: componentes instalados');
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssInstall then
    InstalarComponentes;
end;
