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
spanish.WelcomeLabel2=Este asistente instalará [name/ver] en su equipo.%n%nSe necesita conexión a internet durante la instalación (se descargan unos 150 MB; si no tiene internet, vea la instalación sin conexión en el manual). Después la aplicación funciona sin conexión.%n%nSe recomienda cerrar los demás programas antes de continuar.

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

function ParteLocal(I: Integer; Tmp: String): Boolean;
var Src: String;
begin
  { instalación SIN conexión: si las partes .zip.00N están junto al instalador, se usan sin descargar nada }
  Result := False;
  Src := ExtractFilePath(ExpandConstant('{srcexe}')) + PartName(I);
  if not FileExists(Src) then Src := ExtractFilePath(ExpandConstant('{srcexe}')) + 'payload\' + PartName(I);
  if FileExists(Src) then
    if SameText(GetSHA256OfFile(Src), PartSha(I)) then
      Result := FileCopy(Src, Tmp + '\' + PartName(I), False)
    else
      Log('JB: ' + Src + ' existe pero su SHA-256 no coincide; se descargará');
end;

function ParteDescargada(I: Integer; Tmp: String; var Ultimo: String): Boolean;
var Ronda, K: Integer; Base: String;
begin
  Result := False;
  for Ronda := 1 to 2 do                                   { 2 rondas por los 3 espejos antes de rendirse }
    for K := 1 to 3 do
    begin
      case K of
        1: Base := PayloadUrl;
        2: Base := PayloadUrl2;
      else Base := PayloadUrl3;
      end;
      try
        Log('JB: descargando ' + PartName(I) + ' desde ' + Base);
        DownloadTemporaryFile(Base + '/' + PartName(I), PartName(I), PartSha(I), @OnDownloadProgress);
        Result := True;
        Exit;
      except
        Ultimo := GetExceptionMessage;
        Log('JB: fallo la descarga (' + Base + '): ' + Ultimo);
        DeleteFile(Tmp + '\' + PartName(I));
      end;
      WizardForm.StatusLabel.Caption := 'Reintentando la descarga de la parte ' + IntToStr(I) + '...';
      Sleep(1500);
    end;
end;

procedure InstalarComponentes;
var
  I, Rc: Integer;
  Lista, Tmp, App, Detalle, Ultimo: String;
begin
  Tmp := ExpandConstant('{tmp}');
  App := ExpandConstant('{app}');
  Lista := '';
  Log('JB: obteniendo ' + IntToStr(PartCount) + ' parte(s)');
  for I := 1 to PartCount do
  begin
    WizardForm.StatusLabel.Caption := 'Obteniendo componentes (parte ' + IntToStr(I) + ' de ' + IntToStr(PartCount) + ')...';
    if ParteLocal(I, Tmp) then
      Log('JB: parte ' + IntToStr(I) + ' tomada de la carpeta del instalador (sin conexion)')
    else if not ParteDescargada(I, Tmp, Ultimo) then
      RaiseException('No se pudo descargar el programa (la computadora no logra conectarse a GitHub: ' + Ultimo + ').' + #13#10#13#10 +
                     'Qué hacer:' + #13#10 +
                     '1) Verifique que tiene internet y que su red/antivirus/proxy permite github.com, raw.githubusercontent.com y cdn.jsdelivr.net; luego repita la instalación.' + #13#10 +
                     '2) O instale SIN conexión: con otra computadora (o desde su celular) descargue los 4 archivos JBReportesSIGEP.zip.001 a .004 de github.com/blancojaime/Factura (carpeta descargas/payload), ' +
                     'cópielos en la MISMA carpeta de este instalador y vuelva a ejecutarlo.');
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
