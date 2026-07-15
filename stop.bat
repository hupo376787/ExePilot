@echo off
setlocal EnableExtensions
cd /d "%~dp0"

set "TASK_NAME=ExePilot"
set "MAIN_PY=%~dp0main.py"

echo Stopping ExePilot...

powershell.exe -NoProfile -ExecutionPolicy Bypass -Command ^
  "$ErrorActionPreference='SilentlyContinue';" ^
  "$taskName='%TASK_NAME%';" ^
  "$main=[System.IO.Path]::GetFullPath('%MAIN_PY%');" ^
  "Stop-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue;" ^
  "$procs=Get-CimInstance Win32_Process | Where-Object { ($_.Name -eq 'python.exe' -or $_.Name -eq 'pythonw.exe') -and $_.CommandLine -and $_.CommandLine.Contains($main) };" ^
  "$count=0;" ^
  "foreach($p in $procs){ Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue; $count++ };" ^
  "Start-Sleep -Milliseconds 500;" ^
  "$listener=Get-NetTCPConnection -LocalPort 5201 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1;" ^
  "if($listener){ Write-Host ('[WARN] Port 5201 is still listening. PID=' + $listener.OwningProcess) -ForegroundColor Yellow; exit 2 }" ^
  "else { Write-Host ('[OK] ExePilot stopped. Processes terminated: ' + $count) -ForegroundColor Green; exit 0 }"

set "EXIT_CODE=%ERRORLEVEL%"
if not "%EXIT_CODE%"=="0" (
    echo.
    echo ExePilot may still be running. Check the PID shown above.
    if not defined EXEPILOT_NONINTERACTIVE pause
    exit /b %EXIT_CODE%
)

exit /b 0
