; Instalador de ISLAND CREW IA CALL CENTER para Windows (NSIS). Instala solo para el usuario actual (sin administrador).
Unicode true
!include "MUI2.nsh"
!include "LogicLib.nsh"

!define APPNAME "Island Crew IA CALL CENTER SOFTWARE AND HARDWARE"
!define VERSION "1.3.0"
Name "${APPNAME}"
OutFile "Island-Crew-IA-Call-Center-Setup-${VERSION}.exe"
InstallDir "$LOCALAPPDATA\IslandCrewAIOffice"
RequestExecutionLevel user
SetCompressor /SOLID lzma

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Spanish"

Section "Instalar"
  SetOutPath "$INSTDIR"
  File /r "payload\*.*"
  ; Prepara Python, la IA local y la voz (ventana visible con el progreso; tarda varios minutos)
  ExecWait 'powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\scripts\install.ps1"' $0
  ${If} $0 != 0
    MessageBox MB_ICONEXCLAMATION "La preparación terminó con un error (código $0). Revisa la ventana azul o ejecuta de nuevo el instalador."
  ${EndIf}
  WriteUninstaller "$INSTDIR\Desinstalar.exe"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\IslandCrewAIOffice" "DisplayName" "${APPNAME}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\IslandCrewAIOffice" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\IslandCrewAIOffice" "UninstallString" '"$INSTDIR\Desinstalar.exe"'
SectionEnd

Section "Uninstall"
  ; Se conservan los datos (carpeta data) y la configuracion (.env) del usuario
  Delete "$DESKTOP\Island Crew IA CALL CENTER SOFTWARE AND HARDWARE.lnk"
  Delete "$SMPROGRAMS\Island Crew IA CALL CENTER SOFTWARE AND HARDWARE.lnk"
  RMDir /r "$INSTDIR\backend"
  RMDir /r "$INSTDIR\frontend"
  RMDir /r "$INSTDIR\scripts"
  RMDir /r "$INSTDIR\infrastructure"
  RMDir /r "$INSTDIR\desktop"
  RMDir /r "$INSTDIR\docs"
  RMDir /r "$INSTDIR\LICENSES"
  RMDir /r "$INSTDIR\.venv"
  Delete "$INSTDIR\*.txt"
  Delete "$INSTDIR\*.md"
  Delete "$INSTDIR\.env.example"
  Delete "$INSTDIR\Desinstalar.exe"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\IslandCrewAIOffice"
  RMDir "$INSTDIR"
SectionEnd
