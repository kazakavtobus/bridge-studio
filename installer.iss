#ifndef AppVersion
  #define AppVersion "0.5.0"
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
Filename: "{app}\Bridge.exe"; Description: "{cm:LaunchProgram,Bridge Studio}"; Flags: nowait postinstall skipifsilent
