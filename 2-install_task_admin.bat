@echo off
setlocal EnableExtensions
cd /d "%~dp0"

set "TASK_NAME=ExePilot"
set "APP_DIR=%~dp0"
set "PYTHONW=%APP_DIR%.venv\Scripts\pythonw.exe"
set "MAIN=%APP_DIR%main.py"

echo ========================================
echo ExePilot Auto Start Installer
echo ========================================
echo.

if not exist "%PYTHONW%" (
    echo [ERROR] Cannot find:
    echo %PYTHONW%
    echo.
    echo Please run 1-install_deps.bat first.
    pause
    exit /b 1
)

if not exist "%MAIN%" (
    echo [ERROR] Cannot find:
    echo %MAIN%
    pause
    exit /b 1
)

rem Delete old task first, ignore error if it does not exist.
schtasks /Delete /TN "%TASK_NAME%" /F >nul 2>&1

rem Use PowerShell only during installation to register a task whose action
rem directly starts pythonw.exe. At login there is no cmd.exe window.
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command ^
  "$action = New-ScheduledTaskAction -Execute '%PYTHONW%' -Argument ('\"%MAIN%\"') -WorkingDirectory '%APP_DIR%';" ^
  "$trigger = New-ScheduledTaskTrigger -AtLogOn;" ^
  "$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Highest;" ^
  "Register-ScheduledTask -TaskName '%TASK_NAME%' -Action $action -Trigger $trigger -Principal $principal -Force | Out-Null"

if errorlevel 1 (
    echo.
    echo [ERROR] Failed to create scheduled task.
    echo Please right-click this bat and choose "Run as administrator".
    pause
    exit /b 1
)

echo.
echo [OK] Scheduled task created: %TASK_NAME%
echo [OK] Startup program: %PYTHONW%
echo [OK] No CMD window will be shown at login.
echo.
echo Starting ExePilot now...
schtasks /Run /TN "%TASK_NAME%" >nul

if errorlevel 1 (
    echo [WARN] Task was created, but could not be started immediately.
    echo It will run automatically at the next Windows logon.
) else (
    echo [OK] ExePilot task started.
)

echo.
echo Open: http://127.0.0.1:5201
pause
