@echo off
setlocal EnableExtensions
cd /d "%~dp0"

set "LAUNCHER_HOST=0.0.0.0"
set "LAUNCHER_PORT=5201"
set "LAUNCHER_CONFIG=%~dp0apps.json"
set "LAUNCHER_LOG=%~dp0launch.log"

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Cannot find .venv\Scripts\python.exe
    echo Please run 1-install_deps.bat first.
    echo.
    if not defined EXEPILOT_NONINTERACTIVE pause
    exit /b 1
)

for /f "usebackq delims=" %%P in (`powershell.exe -NoProfile -Command "$c=Get-NetTCPConnection -LocalPort 5201 -State Listen -ErrorAction SilentlyContinue ^| Select-Object -First 1; if($c){$c.OwningProcess}"`) do set "PORT_PID=%%P"

if defined PORT_PID (
    echo [INFO] Port 5201 is already listening.
    echo PID: %PORT_PID%
    echo.
    powershell.exe -NoProfile -Command "Get-CimInstance Win32_Process -Filter 'ProcessId=%PORT_PID%' | Select-Object ProcessId,SessionId,ExecutablePath,CommandLine | Format-List"
    echo.
    echo ExePilot is probably already running in the background.
    echo To restart it, use 2-install_task_admin.bat or stop the existing ExePilot process first.
    echo.
    if not defined EXEPILOT_NONINTERACTIVE pause
    exit /b 0
)

echo Starting ExePilot in debug console mode...
echo.
".venv\Scripts\python.exe" "%~dp0main.py"

set "EXIT_CODE=%ERRORLEVEL%"
echo.
echo ExePilot exited. Exit code: %EXIT_CODE%
echo Check exepilot_startup.log for details.
echo.
if not defined EXEPILOT_NONINTERACTIVE pause
exit /b %EXIT_CODE%
