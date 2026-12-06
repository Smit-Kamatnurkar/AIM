; Inno Setup installer configuration for AIM — AI Intelligent Memory
; Build with: iscc aim.iss
; Version can be overridden: iscc /DMyAppVersion=0.1.0 aim.iss

#define MyAppName "AIM"
#define MyAppFullName "AIM — AI Intelligent Memory"
#define MyAppVersion "0.1.0"
#define MyAppPublisher "AIM Contributors"
#define MyAppURL "https://github.com/Smit-Kamatnurkar/AIM---AI-Intelligent-Memory"
#define MyAppExeName "aim.exe"
#define MyAppApiExeName "aim-api.exe"
#define MyAppMcpExeName "aim-mcp.exe"
#define MyAppIconPath "..\assets\icons\windows\aim.ico"

[Setup]
AppId={{8F6E2C4D-9B1A-4D7E-A3C2-5E1F8A9D04B2}
AppName={#MyAppFullName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppFullName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}/issues
AppUpdatesURL={#MyAppURL}/releases
DefaultDirName={autopf}\AIM
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
OutputDir=..\..\dist\windows
OutputBaseFilename=AIM-Setup-{#MyAppVersion}
SetupIconFile={#MyAppIconPath}
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
ChangesEnvironment=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes
UninstallFilesDir={app}\uninstall

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "addtopath"; Description: "Add AIM to user PATH (recommended)"; GroupDescription: "System Integration:"; Flags: checkedonce

[Files]
; Main application files
Source: "..\..\dist\aim\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; Icon for uninstaller
Source: "{#MyAppIconPath}"; DestDir: "{app}\assets\icons\windows"; Flags: ignoreversion

[Icons]
Name: "{group}\AIM CLI"; Filename: "{app}\{#MyAppExeName}"; Parameters: "--help"; IconFilename: "{app}\assets\icons\windows\aim.ico"
Name: "{group}\AIM API Server"; Filename: "{app}\{#MyAppApiExeName}"; IconFilename: "{app}\assets\icons\windows\aim.ico"
Name: "{group}\AIM MCP Server"; Filename: "{app}\{#MyAppMcpExeName}"; IconFilename: "{app}\assets\icons\windows\aim.ico"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"; IconFilename: "{app}\assets\icons\windows\aim.ico"
Name: "{autodesktop}\AIM CLI"; Filename: "{app}\{#MyAppExeName}"; Parameters: "--help"; IconFilename: "{app}\assets\icons\windows\aim.ico"; Tasks: desktopicon
Name: "{autodesktop}\AIM API Server"; Filename: "{app}\{#MyAppApiExeName}"; IconFilename: "{app}\assets\icons\windows\aim.ico"; Tasks: desktopicon

[Registry]
; Add to user PATH if requested
Root: HKCU; Subkey: "Environment"; ValueType: expandsz; ValueName: "Path"; ValueData: "{olddata};{app}"; Tasks: addtopath; Check: NeedsAddPath('{app}')

[Run]
; Optional: Launch CLI help after install
Filename: "{app}\{#MyAppExeName}"; Parameters: "--help"; Description: "{cm:LaunchProgram,{#StringChange(MyAppFullName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
; Preserve user data on uninstall
Filename: "{cmd}"; Parameters: "/c echo AIM uninstalled. Your data in %USERPROFILE%\.aim\ is preserved."; Flags: runhidden

[Code]
function NeedsAddPath(Param: string): boolean;
var
  OrigPath: string;
begin
  if not RegQueryStringValue(HKEY_CURRENT_USER, 'Environment', 'Path', OrigPath) then
  begin
    Result := True;
    exit;
  end;
  Result := Pos(';' + Param + ';', ';' + OrigPath + ';') = 0;
end.

function InitializeSetup(): Boolean;
begin
  // Check for existing installation
  Result := True;
end.