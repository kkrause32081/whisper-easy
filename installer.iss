; Whisper Easy installer script
; Revision: rev A   Date: 2026-12-11
; Build:    ISCC.exe installer.iss   (run after PyInstaller and model download)

#define MyAppName "Whisper Easy"
#define MyAppVersion "1.0.0"

[Setup]
AppId={{B6E1D7C2-5C4B-4B8E-9A55-3E0B7D2A9F11}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
OutputDir=installer_output
OutputBaseFilename=WhisperEasy-Setup
Compression=lzma2/fast
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
DisableProgramGroupPage=yes
WizardStyle=modern
UninstallDisplayIcon={app}\WhisperEasy.exe

[Tasks]
Name: "desktopicon"; Description: "Put a shortcut on the Desktop"; GroupDescription: "Shortcuts:"; Flags: checkedonce

[Files]
Source: "dist\WhisperEasy\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "model\*"; DestDir: "{app}\model"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\WhisperEasy.exe"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\WhisperEasy.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\WhisperEasy.exe"; Description: "Start Whisper Easy now"; Flags: nowait postinstall skipifsilent
