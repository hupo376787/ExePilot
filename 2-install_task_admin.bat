@echo off
setlocal EnableExtensions
cd /d "%~dp0"

set "TASK_NAME=ExePilot"
set "APP_DIR=%~dp0"
set "PYTHONW=%~dp0.venv\Scripts\pythonw.exe"
set "MAIN_PY=%~dp0main.py"

if not exist "%PYTHONW%" (
    echo [ERROR] Cannot find:
    echo %PYTHONW%
    echo.
    echo Please run 1-install_deps.bat first.
    pause
    exit /b 1
)

if not exist "%MAIN_PY%" (
    echo [ERROR] Cannot find:
    echo %MAIN_PY%
    pause
    exit /b 1
)

echo Reinstalling scheduled task: %TASK_NAME%
echo.

powershell.exe -NoProfile -ExecutionPolicy Bypass -Command ^
  "$ErrorActionPreference='Stop';" ^
  "$taskName='%TASK_NAME%';" ^
  "$exe='%PYTHONW%';" ^
  "$main='%MAIN_PY%';" ^
  "$work='%APP_DIR%';" ^
  "$user=[System.Security.Principal.WindowsIdentity]::GetCurrent().Name;" ^
  "Stop-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue;" ^
  "Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction SilentlyContinue;" ^
  "$listener=Get-NetTCPConnection -LocalPort 5201 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1;" ^
  "if($listener){$p=Get-CimInstance Win32_Process -Filter ('ProcessId=' + $listener.OwningProcess) -ErrorAction SilentlyContinue; if($p -and $p.CommandLine -match 'main.py'){Stop-Process -Id $listener.OwningProcess -Force -ErrorAction SilentlyContinue; Start-Sleep -Seconds 1}};" ^
  "$action=New-ScheduledTaskAction -Execute $exe -Argument ('\"' + $main + '\"') -WorkingDirectory $work;" ^
  "$trigger=New-ScheduledTaskTrigger -AtLogOn -User $user;" ^
  "$settings=New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit ([TimeSpan]::Zero);" ^
  "$principal=New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited;" ^
  "Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Description 'ExePilot interactive FastAPI launcher' | Out-Null;" ^
  "Start-ScheduledTask -TaskName $taskName;" ^
  "Start-Sleep -Seconds 3;" ^
  "$info=Get-ScheduledTaskInfo -TaskName $taskName;" ^
  "$task=Get-ScheduledTask -TaskName $taskName;" ^
  "Write-Host ('Task state: ' + $task.State);" ^
  "Write-Host ('Last result: ' + $info.LastTaskResult);" ^
  "Write-Host ('User: ' + $user);"

if errorlevel 1 (
    echo.
    echo [ERROR] Failed to install or start scheduled task.
    echo Please run this file as Administrator.
    pause
    exit /b 1
)

echo.
echo Checking port 5201...
timeout /t 2 /nobreak >nul
powershell.exe -NoProfile -Command "$c=Get-NetTCPConnection -LocalPort 5201 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1; if($c){Write-Host ('[OK] Port 5201 is listening. PID=' + $c.OwningProcess) -ForegroundColor Green; Get-CimInstance Win32_Process -Filter ('ProcessId=' + $c.OwningProcess) | Select ProcessId,SessionId,ExecutablePath,CommandLine | Format-List; exit 0}else{Write-Host '[ERROR] Port 5201 is NOT listening.' -ForegroundColor Red; exit 1}"

if errorlevel 1 (
    echo.
    echo Check exepilot_startup.log.
    pause
    exit /b 1
)

echo.
echo [OK] ExePilot is running in the interactive user session without a CMD window.
echo Local URL: http://127.0.0.1:5201
pause
