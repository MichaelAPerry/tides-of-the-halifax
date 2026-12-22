Unicode True
RequestExecutionLevel user
Name "Tides of the Halifax"
OutFile "Tides-of-the-Halifax-Setup.exe"
InstallDir "$LOCALAPPDATA\Programs\Tides of the Halifax"
Icon "tides.ico"
UninstallIcon "tides.ico"
SetCompress off
!include "MUI2.nsh"
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\TidesHalifax"
!define MUI_ABORTWARNING
!define MUI_WELCOMEFINISHPAGE_BITMAP "setup.bmp"
!define MUI_FINISHPAGE_RUN "$INSTDIR\Tides.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Open Tides of the Halifax"
!define MUI_FINISHPAGE_TEXT "The launcher is ready. Choose Play Halifax River to install the expansion. Close Cast n Chill and wait for Steam Cloud to sync before switching modes."
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Section
 SetShellVarContext current
 SetOutPath "$INSTDIR"
 File "dist\Tides.exe"
 File "ThirdParty.txt"
 File "..\Guide.txt"
 WriteUninstaller "$INSTDIR\Uninstall.exe"
 CreateShortcut "$SMPROGRAMS\Tides of the Halifax.lnk" "$INSTDIR\Tides.exe"
 WriteRegStr HKCU "${KEY}" "DisplayName" "Tides of the Halifax"
 WriteRegStr HKCU "${KEY}" "DisplayVersion" "1.0.0"
 WriteRegStr HKCU "${KEY}" "DisplayIcon" "$INSTDIR\Tides.exe"
 WriteRegStr HKCU "${KEY}" "InstallLocation" "$INSTDIR"
 WriteRegStr HKCU "${KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
 WriteRegDWORD HKCU "${KEY}" "NoModify" 1
 WriteRegDWORD HKCU "${KEY}" "NoRepair" 1
SectionEnd

Section "Uninstall"
 SetShellVarContext current
 ExecWait '"$INSTDIR\Tides.exe" --can-uninstall' $0
 IfErrors blocked
 IntCmp $0 0 proceed blocked blocked
 blocked:
 MessageBox MB_OK "Open Tides of the Halifax and choose Remove expansion before uninstalling. Your backups will be kept." /SD IDOK
 SetErrorLevel 1
 Abort
 proceed:
 Delete "$SMPROGRAMS\Tides of the Halifax.lnk"
 Delete "$INSTDIR\Tides.exe"
 Delete "$INSTDIR\ThirdParty.txt"
 Delete "$INSTDIR\Guide.txt"
 Delete "$INSTDIR\Uninstall.exe"
 DeleteRegKey HKCU "${KEY}"
 RMDir "$INSTDIR"
SectionEnd
