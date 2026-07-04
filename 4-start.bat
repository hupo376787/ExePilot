@echo off
setlocal
cd /d "%~dp0"

set LAUNCHER_HOST=0.0.0.0
set LAUNCHER_PORT=5201
set LAUNCHER_CONFIG=%~dp0apps.json
set LAUNCHER_LOG=%~dp0launch.log

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Cannot find .venv\Scripts\python.exe
    echo Please run install_deps.bat first, or execute:
    echo python -m venv .venv
    echo .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    pause
    exit /b 1
)

".venv\Scripts\python.exe" "%~dp0main.py"
