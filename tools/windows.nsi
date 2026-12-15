Unicode true
RequestExecutionLevel user
!include "MUI2.nsh"
!include "nsDialogs.nsh"
!include "LogicLib.nsh"
!include "x64.nsh"
!define ARP "Software\Microsoft\Windows\CurrentVersion\Uninstall\StickerDock"
!define PANEL "$INSTDIR\app\panel\StickerDockPanel.exe"
Name "StickerDock"
!ifdef TEST_BUILD
OutFile "TestSetup.exe"
!else
OutFile "StickerDock-Setup-x64.exe"
!endif
!if /FileExists "../../app/panel/panel.ico"
!define MUI_ICON "../../app/panel/panel.ico"
!define MUI_UNICON "../../app/panel/panel.ico"
!endif
SetCompressor /FINAL zlib
ShowInstDetails nevershow
ShowUninstDetails nevershow
BrandingText "StickerDock  ·  Windows x64"
Var login
Var deskBox
Var menuBox
Var combo
Var mask
Var key

Page custom Options SaveOptions
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\StickerDock.exe"
!define MUI_FINISHPAGE_RUN_TEXT "现在打开快速选图"
!define MUI_FINISHPAGE_TEXT "按所选热键或双击托盘图标选图。右键托盘图标可以打开完整图库、导入表情，或更改启动设置。"
!insertmacro MUI_PAGE_FINISH
!define MUI_UNCONFIRMPAGE_TEXT_TOP "卸载 StickerDock 并移除本安装创建的快捷方式。图库、收藏、设置和本地缓存将保留在安装目录。"
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "SimpChinese"

!macro RequireClosed
  IfFileExists "$INSTDIR\StickerDock.exe" 0 closed
  ClearErrors
  FileOpen $0 "$INSTDIR\StickerDock.exe" a
  IfErrors busy
  FileClose $0
  Goto closed
  busy:
    MessageBox MB_OK|MB_ICONEXCLAMATION "请先右键托盘图标退出 StickerDock，然后重试。若已退出，请检查安装目录是否可写。" /SD IDOK
    SetErrorLevel 2
    Abort
  closed:
!macroend
Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_OK|MB_ICONSTOP "需要 64 位 Windows。" /SD IDOK
    Abort
  ${EndIf}
  SetShellVarContext current
  !ifdef TEST_BUILD
    StrCpy $INSTDIR "$EXEDIR\TestApp"
  !else
    StrCpy $INSTDIR "$LOCALAPPDATA\Programs\StickerDock"
  !endif
  StrCpy $mask 6
  StrCpy $key 0
  IfFileExists "$INSTDIR\*.*" 0 done
  IfFileExists "$INSTDIR\StickerDock.exe" 0 residual
  IfFileExists "$INSTDIR\Uninstall.exe" 0 conflict
  IfFileExists "${PANEL}" 0 conflict
  !insertmacro RequireClosed
  ClearErrors
  ExecWait '"${PANEL}" --link-state' $0
  IfErrors conflict
  ${If} $0 > 7
  ${OrIf} $0 < 0
    Goto conflict
  ${EndIf}
  StrCpy $mask $0
  Goto done
  residual:
    IfFileExists "$INSTDIR\app\*.*" conflict
    IfFileExists "$INSTDIR\_internal\*.*" conflict
    IfFileExists "$INSTDIR\index.html" conflict
    IfFileExists "$INSTDIR\LICENSE" conflict
    IfFileExists "$INSTDIR\panel.html" conflict
    IfFileExists "$INSTDIR\Uninstall.exe" conflict
    IfFileExists "$INSTDIR\licenses\*.*" conflict
    Goto done
  conflict:
    MessageBox MB_OK|MB_ICONSTOP "安装目录已有其他文件或无法读取旧版设置，请先检查 $INSTDIR。" /SD IDOK
    SetErrorLevel 3
    Abort
  done:
FunctionEnd

!macro CheckFlag control bit
  IntOp $0 $mask & ${bit}
  ${If} $0 != 0
    ${NSD_Check} ${control}
  ${EndIf}
!macroend
!macro SaveFlag control bit
  ${NSD_GetState} ${control} $0
  ${If} $0 == ${BST_CHECKED}
    IntOp $mask $mask | ${bit}
  ${EndIf}
!macroend

Function Options
  !insertmacro MUI_HEADER_TEXT "选择启动方式" "安装到当前用户的应用目录，无需管理员权限。"
  nsDialogs::Create 1018
  Pop $0
  ${If} $0 == error
    Abort
  ${EndIf}
  ${NSD_CreateCheckbox} 0 3u 100% 13u "登录 Windows 时自动启动，仅驻留托盘"
  Pop $login
  ${NSD_CreateCheckbox} 0 22u 100% 13u "创建桌面快捷方式"
  Pop $deskBox
  ${NSD_CreateCheckbox} 0 41u 100% 13u "创建开始菜单快捷方式"
  Pop $menuBox
  !insertmacro CheckFlag $login 1
  !insertmacro CheckFlag $deskBox 2
  !insertmacro CheckFlag $menuBox 4
  ${NSD_CreateLabel} 0 65u 100% 11u "呼出快速选图"
  Pop $0
  ${NSD_CreateDropList} 0 78u 100% 100u ""
  Pop $combo
  ${NSD_CB_AddString} $combo "保留原设置（首次使用 Alt + Q）"
  ${NSD_CB_AddString} $combo "Alt + Q"
  ${NSD_CB_AddString} $combo "F8"
  ${NSD_CB_AddString} $combo "Alt + X"
  ${NSD_CB_AddString} $combo "Alt + B"
  ${NSD_CB_AddString} $combo "Ctrl + Alt + B"
  SendMessage $combo 0x14E $key 0
  ${NSD_CreateLabel} 0 103u 100% 20u "以上选项可在托盘右键菜单中更改。热键冲突时会尝试其他组合。"
  Pop $0
  ${NSD_CreateLabel} 0 124u 100% 24u "安装位置  $INSTDIR"
  Pop $0
  nsDialogs::Show
FunctionEnd
Function SaveOptions
  StrCpy $mask 0
  !insertmacro SaveFlag $login 1
  !insertmacro SaveFlag $deskBox 2
  !insertmacro SaveFlag $menuBox 4
  SendMessage $combo 0x147 0 0 $key
FunctionEnd

Section
  !insertmacro RequireClosed
  SetOutPath "$INSTDIR"
  File /r "dist\StickerDock\*"
  !ifdef TEST_BUILD
    SetOutPath "$INSTDIR\app\panel"
    File "testpanel\StickerDockPanel.exe"
    SetOutPath "$INSTDIR"
  !endif
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  !ifndef TEST_BUILD
    WriteRegStr HKCU "${ARP}" "DisplayName" "StickerDock"
    WriteRegStr HKCU "${ARP}" "DisplayIcon" "$INSTDIR\StickerDock.exe"
    WriteRegStr HKCU "${ARP}" "InstallLocation" "$INSTDIR"
    WriteRegStr HKCU "${ARP}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
    WriteRegDWORD HKCU "${ARP}" "NoModify" 1
    WriteRegDWORD HKCU "${ARP}" "NoRepair" 1
  !endif
  ClearErrors
  ExecWait '"${PANEL}" --set-links $mask $key' $0
  IfErrors warn
  StrCmp $0 "0" done
  warn:
    MessageBox MB_OK|MB_ICONEXCLAMATION "部分设置无法保存。请检查同名快捷方式，或右键托盘图标重试。" /SD IDOK
    SetErrorLevel 4
  done:
SectionEnd

Function un.onInit
  SetShellVarContext current
  !insertmacro RequireClosed
FunctionEnd
Section "Uninstall"
  !insertmacro RequireClosed
  ClearErrors
  ExecWait '"${PANEL}" --set-links 0 0' $0
  IfErrors warn
  StrCmp $0 "0" done
  warn:
    MessageBox MB_OK|MB_ICONEXCLAMATION "部分快捷方式可能需要手动移除。" /SD IDOK
  done:
  !ifndef TEST_BUILD
    DeleteRegKey HKCU "${ARP}"
  !endif
  !include "files.nsh"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd
