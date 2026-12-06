#define MyAppName "Micro Integrated AI Object Detection"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Micro Integrated Semiconductor Systems Pvt. Ltd."
#define MyAppExeName "MicroIntegratedObjectDetector.exe"

[Setup]
AppId={{6C4A6A3D-6FC3-4FC0-8A0B-57D09B2E3B12}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\MicroIntegratedObjectDetector
DefaultGroupName={#MyAppName}
OutputDir=installer_output
OutputBaseFilename=MicroIntegratedObjectDetector_Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=lowest

[Files]
Source: "dist\MicroIntegratedObjectDetector\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent
