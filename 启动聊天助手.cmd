@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set "PYW=pythonw.exe"
if exist "%~dp0.venv\Scripts\pythonw.exe" set "PYW=%~dp0.venv\Scripts\pythonw.exe"
if /i "%~1"=="--check" goto check
start "" "%PYW%" -X utf8 "%~dp0app\quickstart.pyw"
exit /b
:check
if not exist "app\panel\StickerDockPanel.exe" exit /b 1
call "启动图库.cmd" --check
exit /b %errorlevel%
