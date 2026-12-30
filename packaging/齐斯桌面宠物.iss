#define MyAppName "齐斯桌面宠物"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "齐斯桌面宠物"
#define MyAppExeName "齐斯桌面宠物.exe"
#define BuildDir "..\dist\齐斯桌面宠物"

[Setup]
AppId={{A7E4C1D2-5F3B-4C8A-9E61-74B0D2F5A3C8}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\齐斯桌面宠物
DefaultGroupName=齐斯桌面宠物
DisableProgramGroupPage=yes
OutputDir=..\dist
OutputBaseFilename=齐斯桌面宠物_Setup
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\齐斯桌面宠物.exe
UninstallDisplayName=齐斯桌面宠物
SetupIconFile=..\normal.ico
SetupLogging=yes

[Languages]
Name: "chinesesimplified"; MessagesFile: "ChineseSimplified.isl"

[Tasks]
Name: "desktopicon"; Description: "创建桌面快捷方式"; GroupDescription: "附加任务："; Flags: unchecked

[Files]
Source: "{#BuildDir}\齐斯桌面宠物.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#BuildDir}\_internal\*"; DestDir: "{app}\_internal"; Flags: ignoreversion recursesubdirs createallsubdirs

[Dirs]
Name: "{app}\data"; Flags: uninsneveruninstall
Name: "{app}\music"; Flags: uninsneveruninstall

[Icons]
Name: "{autoprograms}\齐斯桌面宠物"; Filename: "{app}\齐斯桌面宠物.exe"
Name: "{autodesktop}\齐斯桌面宠物"; Filename: "{app}\齐斯桌面宠物.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\齐斯桌面宠物.exe"; Description: "启动 齐斯桌面宠物"; Flags: nowait postinstall skipifsilent
