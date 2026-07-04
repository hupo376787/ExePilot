@echo off
setlocal

set "TASK_NAME=ExePilot"

schtasks /End /TN "%TASK_NAME%" >nul 2>&1
schtasks /Delete /TN "%TASK_NAME%" /F

if errorlevel 1 (
    echo [WARN] Task not found or failed to delete.
) else (
    echo [OK] Scheduled task removed: %TASK_NAME%
)

pause
