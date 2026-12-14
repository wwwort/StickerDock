@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set "PYTHON_EXE=python"
if exist "%~dp0.venv\Scripts\python.exe" set "PYTHON_EXE=%~dp0.venv\Scripts\python.exe"
if /i "%~1"=="--check" goto check
"%PYTHON_EXE%" -X utf8 app\server.py
if errorlevel 1 (
  echo 服务启动失败，已打开轻量版图库。请检查 Python 依赖。
  start "" "%~dp0index.html"
  pause
)
exit /b
:check
"%PYTHON_EXE%" -X utf8 app\server.py --check
exit /b %errorlevel%
