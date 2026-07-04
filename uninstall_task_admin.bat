@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "Stop-ScheduledTask -TaskName 'ExePilot' -ErrorAction SilentlyContinue; Unregister-ScheduledTask -TaskName 'ExePilot' -Confirm:$false -ErrorAction SilentlyContinue"
echo ExePilot scheduled task removed.
pause
