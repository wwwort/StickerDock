# Rebuild the x64 Windows tray picker. No installer or registry changes.
param([switch]$Next, [switch]$TestLinks)
$ErrorActionPreference = 'Stop'
$OutputName = if ($Next) { 'StickerDockPanel.next.exe' } else { 'StickerDockPanel.exe' }
$Root = Split-Path -Parent $PSScriptRoot
Push-Location (Join-Path $Root 'app\panel')
try {
    $Compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
    $Wpf = Join-Path (Split-Path -Parent $Compiler) 'WPF'
    $IconOption = @()
    if (Test-Path -LiteralPath 'panel.ico') { $IconOption = @('/win32icon:panel.ico') }
    $Defines = @()
    if ($TestLinks) {
        $TestFolder = Join-Path $Root 'work\winbuild\testpanel'
        New-Item -ItemType Directory -Force -Path $TestFolder | Out-Null
        $OutputName = Join-Path $TestFolder 'StickerDockPanel.exe'
        $Defines = @('/define:LINK_TEST')
    }
    & $Compiler @Defines /nologo /target:winexe /platform:x64 /optimize+ /utf8output /codepage:65001 @IconOption /reference:Microsoft.CSharp.dll /reference:System.dll /reference:System.Core.dll /reference:System.Windows.Forms.dll /reference:System.Drawing.dll /reference:Microsoft.Web.WebView2.Core.dll /reference:Microsoft.Web.WebView2.WinForms.dll "/reference:$Wpf\UIAutomationClient.dll" "/reference:$Wpf\UIAutomationTypes.dll" "/reference:$Wpf\WindowsBase.dll" "/out:$OutputName" Picker.cs ShellLinks.cs
    if ($LASTEXITCODE -ne 0) { throw "Build failed ($LASTEXITCODE)" }
    Get-Item -LiteralPath $OutputName | Select-Object Name,Length
} finally {
    Pop-Location
}
