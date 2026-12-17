Unicode true
RequestExecutionLevel user
!include "MUI2.nsh"
!include "WordFunc.nsh"

Name "LoweeFox ${VERSION}"
!define UNINSTALL_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\LoweeFox"
!ifdef TEST
  OutFile "build\test-setup.exe"
  SetCompressor zlib
!else
  OutFile "dist\LoweeFox-${VERSION}-Setup.exe"
  SetCompressor /SOLID lzma
  SetCompressorDictSize 16
!endif
SetDatablockOptimize on
!define MUI_ICON "build\LoweeFox.ico"
!define MUI_UNICON "build\LoweeFox.ico"
!define MUI_WELCOMEPAGE_TITLE "Установка LoweeFox ${VERSION}"
!define MUI_WELCOMEPAGE_TEXT "Закройте LoweeFox перед установкой.$\r$\n$\r$\nЕсли браузер уже установлен, новая версия заменит старую. Пароли, закладки и настройки останутся в вашем профиле."
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\LoweeFox.exe"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Russian"

Var stage
Var backup
Var installed

Function .onInit
  !ifdef TEST
    StrCpy $INSTDIR "$EXEDIR\test-install\LoweeFox"
  !else
    StrCpy $INSTDIR "$LOCALAPPDATA\Programs\LoweeFox"
  !endif
  StrCpy $installed ""
  IfFileExists "$INSTDIR\*.*" 0 done
  ReadINIStr $installed "$INSTDIR\install.ini" LoweeFox Version
  ${If} $installed == ""
    MessageBox MB_ICONSTOP "Папка $INSTDIR занята другой программой." /SD IDOK
    SetErrorLevel 1
    Abort
  ${EndIf}
  ${VersionCompare} "$installed" "${VERSION}" $0
  ${If} $0 == 1
    MessageBox MB_ICONSTOP "Уже установлена более новая версия LoweeFox ($installed)." /SD IDOK
    SetErrorLevel 1
    Abort
  ${EndIf}
  done:
FunctionEnd

Section
  SetShellVarContext current
  ; Stage on the same volume so switching versions requires only a rename.
  StrCpy $stage "$INSTDIR.new"
  StrCpy $backup "$INSTDIR.old"
  IfFileExists "$stage\*.*" busy
  IfFileExists "$backup\*.*" busy
  ClearErrors
  CreateDirectory "$stage"
  IfErrors busy
  SetOutPath "$stage"
  SetOverwrite on
  File /r "dist\LoweeFox\*"
  WriteINIStr "$stage\install.ini" LoweeFox Version "${VERSION}"
  WriteUninstaller "$stage\Uninstall.exe"
  IfErrors failed
  SetOutPath "$TEMP"
  ${If} $installed != ""
    ; A running browser holds its executable open. Do not mix versions.
    ClearErrors
    FileOpen $0 "$INSTDIR\app\firefox.exe" a
    IfErrors failed
    FileClose $0
    Rename "$INSTDIR" "$backup"
    IfErrors failed
  ${EndIf}
  ClearErrors
  Rename "$stage" "$INSTDIR"
  IfErrors rollback
  ${If} $installed != ""
    RMDir /r "$backup"
  ${EndIf}
  !ifndef TEST
    CreateShortcut "$SMPROGRAMS\LoweeFox.lnk" "$INSTDIR\LoweeFox.exe"
    CreateShortcut "$DESKTOP\LoweeFox.lnk" "$INSTDIR\LoweeFox.exe"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayName" "LoweeFox"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayVersion" "${VERSION}"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayIcon" "$INSTDIR\LoweeFox.exe"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "InstallLocation" "$INSTDIR"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
    WriteRegDWORD HKCU "${UNINSTALL_KEY}" "NoModify" 1
    WriteRegDWORD HKCU "${UNINSTALL_KEY}" "NoRepair" 1
  !endif
  Goto done
  rollback:
    ${If} $installed != ""
      Rename "$backup" "$INSTDIR"
    ${EndIf}
  failed:
    SetOutPath "$TEMP"
    RMDir /r "$stage"
  busy:
    MessageBox MB_ICONSTOP "Не удалось установить LoweeFox. Закройте браузер и проверьте папку $INSTDIR." /SD IDOK
    SetErrorLevel 1
    Abort
  done:
SectionEnd

Section "Uninstall"
  SetShellVarContext current
  IfFileExists "$INSTDIR\install.ini" 0 done
  !ifndef TEST
    Delete "$SMPROGRAMS\LoweeFox.lnk"
    Delete "$DESKTOP\LoweeFox.lnk"
    DeleteRegKey HKCU "${UNINSTALL_KEY}"
  !endif
  Delete "$INSTDIR\LoweeFox.exe"
  Delete "$INSTDIR\README.txt"
  Delete "$INSTDIR\install.ini"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir /r "$INSTDIR\app"
  RMDir "$INSTDIR"
  done:
SectionEnd
