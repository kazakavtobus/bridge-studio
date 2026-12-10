#ifndef AppVersion
  #define AppVersion "0.7.4"
#endif
[Setup]
AppId={{8F9D7E74-F233-4AA2-8437-A33C3CA7A72A}
AppName=Bridge Studio
AppVersion={#AppVersion}
DefaultDirName={localappdata}\Programs\Bridge Studio
DefaultGroupName=Bridge Studio
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=output
OutputBaseFilename=Bridge-Setup-{#AppVersion}
SetupIconFile=assets\bridge.ico
UninstallDisplayIcon={app}\Bridge.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
LicenseFile=assets\licenses\NVIDIA-terms.txt
[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"
[Files]
Source: "dist\Bridge\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{autoprograms}\Bridge Studio"; Filename: "{app}\Bridge.exe"
Name: "{autodesktop}\Bridge Studio"; Filename: "{app}\Bridge.exe"; Tasks: desktopicon
[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; Flags: unchecked
[Run]
Filename: "{app}\Bridge.exe"; Description: "{cm:LaunchProgram,Bridge Studio}"; Flags: nowait postinstall skipifsilent; Check: ModelSetupSucceeded

[UninstallDelete]
Type: files; Name: "{app}\models\qwen\qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf"
Type: files; Name: "{app}\models\qwen\qwen2.5-7b-instruct-q4_k_m-00002-of-00002.gguf"
Type: files; Name: "{app}\models\qwen\qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf.part"
Type: files; Name: "{app}\models\qwen\qwen2.5-7b-instruct-q4_k_m-00002-of-00002.gguf.part"
Type: files; Name: "{app}\models\qwen\.verified"
Type: files; Name: "{app}\models\qwen\.verified.tmp"
Type: dirifempty; Name: "{app}\models\qwen"
Type: dirifempty; Name: "{app}\models"

[Code]
var
  ModelReady: Boolean;

function ModelSetupSucceeded: Boolean;
begin
  Result := ModelReady;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  ResultCode: Integer;
  Params: String;
begin
  if CurStep = ssPostInstall then
  begin
    ModelReady := False;
    WizardForm.StatusLabel.Caption := 'Preparing local models...';
    WizardForm.FilenameLabel.Caption := '';
    if WizardSilent then
      Params := '--prepare-models-silent'
    else
      Params := '--prepare-models';
    if Exec(ExpandConstant('{app}\Bridge.exe'), Params, ExpandConstant('{app}'),
      SW_SHOWNORMAL, ewWaitUntilTerminated, ResultCode) then
      ModelReady := ResultCode = 0;
    if not ModelReady then
    begin
      Log('Model preparation did not complete. Launch Bridge to resume.');
      if not WizardSilent then
        SuppressibleMsgBox('Model preparation was not completed. Launch Bridge Studio to resume. / Подготовка моделей не завершена. Запустите Bridge Studio для продолжения.', mbInformation, MB_OK, IDOK);
    end;
  end;
end;

function GetCustomSetupExitCode: Integer;
begin
  if ModelReady then Result := 0 else Result := 20;
end;
