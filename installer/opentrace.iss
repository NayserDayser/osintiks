[Setup]
AppId=OPENTRACE-7C1A4E2B
AppName=OPENTRACE
AppVersion=1.0.0
DefaultDirName={localappdata}\Programs\OPENTRACE
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
MinVersion=10.0.17763
DisableProgramGroupPage=yes
OutputDir=..\dist
OutputBaseFilename=OPENTRACE_Installer
SetupIconFile=opentrace.ico
UninstallDisplayIcon={app}\OPENTRACE.exe
WizardStyle=modern dark
CloseApplications=yes

[Languages]
Name: "ru"; MessagesFile: "compiler:Languages\Russian.isl"

[Files]
Source: "..\dist\OPENTRACE\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{userprograms}\OPENTRACE"; Filename: "{app}\OPENTRACE.exe"
Name: "{userdesktop}\OPENTRACE"; Filename: "{app}\OPENTRACE.exe"

[Run]
Filename: "{app}\OPENTRACE_Launcher.exe"; Description: "Запустить OPENTRACE"; Flags: postinstall nowait skipifsilent

[Code]
procedure CurInstallProgressChanged(CurProgress, MaxProgress: Integer);
begin
  if MaxProgress > 0 then
    WizardForm.StatusLabel.Caption := 'Установка файлов: ' + IntToStr(CurProgress div (MaxProgress div 100 + 1)) + '%';
end;

procedure CurUninstallStepChanged(Step: TUninstallStep);
begin
  if (Step = usPostUninstall) and not UninstallSilent then
    if MsgBox('Удалить также ваши данные (базу и логи)?', mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      DelTree(ExpandConstant('{localappdata}\OPENTRACE'), True, True, True);
end;
