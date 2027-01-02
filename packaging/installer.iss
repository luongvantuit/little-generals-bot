#define Name "Little Generals Bot"
#define Program "little-generals-bot"

[Setup]
AppId={{6E0B3C52-8F5D-4B0B-9E57-2C1D5B7A41F3}
AppName={cm:Title}
AppVersion={#Version}
AppPublisher=luongvantuit
AppPublisherURL=https://github.com/luongvantuit/little-generals-bot
DefaultDirName={localappdata}\Programs\{#Name}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=force
RestartApplications=no
WizardStyle=modern
DisableWelcomePage=no
WizardImageFile=..\build\side.bmp
WizardSmallImageFile=..\build\corner.bmp
SetupIconFile=..\build\icon.ico
UninstallDisplayIcon={app}\{#Program}.exe
UninstallDisplayName={cm:Title}
OutputDir=..\dist
OutputBaseFilename={#Program}-{#Target}-setup

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "vi"; MessagesFile: "Vietnamese.isl"

[CustomMessages]
en.Title={#Name}
vi.Title=Bot Đội Tướng Nhí Nhố
en.DeleteData=Also delete the settings, learned buttons and logs?
vi.DeleteData=Xóa cả cài đặt, nút đã học và nhật ký của bot?

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\{#Program}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs

[Icons]
Name: "{autoprograms}\{cm:Title}"; Filename: "{app}\{#Program}.exe"
Name: "{autodesktop}\{cm:Title}"; Filename: "{app}\{#Program}.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\{#Program}.exe"; Description: "{cm:LaunchProgram,{cm:Title}}"; Flags: nowait postinstall skipifsilent
Filename: "{app}\{#Program}.exe"; Flags: nowait; Check: Reopening

[UninstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Code]
function Reopening: Boolean;
begin
  Result := Pos('/REOPEN', Uppercase(GetCmdTail)) > 0;
end;

procedure CurUninstallStepChanged(Step: TUninstallStep);
var
  DeleteData: Boolean;
  Arguments: String;
  Code: Integer;
begin
  if Step <> usUninstall then
    Exit;
  if UninstallSilent then
    DeleteData := Pos('/DELETEDATA', Uppercase(GetCmdTail)) > 0
  else
    DeleteData := MsgBox(CustomMessage('DeleteData'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES;
  Arguments := 'clean';
  if DeleteData then
    Arguments := 'clean --data';
  Exec(ExpandConstant('{app}\{#Program}-cli.exe'), Arguments, ExpandConstant('{tmp}'), SW_HIDE, ewWaitUntilTerminated, Code);
end;
