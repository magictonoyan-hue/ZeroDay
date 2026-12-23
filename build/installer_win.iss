; Inno Setup script for ZERO-DAY PROTOCOL Windows Installer (ZeroDayProtocol-Setup.exe)
[Setup]
AppName=ZERO-DAY PROTOCOL
AppVersion=9.0
DefaultDirName={localappdata}\Programs\ZeroDayProtocol
DefaultGroupName=ZERO-DAY PROTOCOL
OutputDir=..\dist
OutputBaseFilename=ZeroDayProtocol-Windows-Setup
SetupIconFile=..\assets\logo\zero_day_logo.ico
Compression=lzma2
SolidCompression=yes

[Files]
Source: "..\dist\ZeroDayProtocol\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\ZERO-DAY PROTOCOL"; Filename: "{app}\ZeroDayProtocol.exe"; IconFilename: "{app}\assets\logo\zero_day_logo.ico"
Name: "{userdesktop}\ZERO-DAY PROTOCOL"; Filename: "{app}\ZeroDayProtocol.exe"; IconFilename: "{app}\assets\logo\zero_day_logo.ico"

[Run]
Filename: "{app}\ZeroDayProtocol.exe"; Description: "Launch ZERO-DAY PROTOCOL"; Flags: nowait postinstall skipifsilent
