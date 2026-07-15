@echo off
setlocal EnableExtensions
cd /d "%~dp0"

set "TCP_RULE=ExePilot Tailscale TCP 5201"
set "UDP_RULE_W=ExePilot Tailscale WebRTC UDP pythonw"
set "UDP_RULE_C=ExePilot Tailscale WebRTC UDP python"
set "PORT=5201"
set "PYTHONW=%~dp0.venv\Scripts\pythonw.exe"
set "PYTHON=%~dp0.venv\Scripts\python.exe"

if not exist "%PYTHONW%" (
    echo [ERROR] Cannot find %PYTHONW%
    echo Please run 1-install_deps.bat first.
    pause
    exit /b 1
)

netsh advfirewall firewall delete rule name="%TCP_RULE%" >nul 2>&1
netsh advfirewall firewall delete rule name="%UDP_RULE_W%" >nul 2>&1
netsh advfirewall firewall delete rule name="%UDP_RULE_C%" >nul 2>&1
netsh advfirewall firewall delete rule name="ExePilot Tailscale 5201" >nul 2>&1

netsh advfirewall firewall add rule name="%TCP_RULE%" dir=in action=allow protocol=TCP localport=%PORT% remoteip=100.64.0.0/10
if errorlevel 1 goto :failed

rem WebRTC media uses dynamically allocated UDP ports. Restrict the rule to
rem ExePilot's virtual-environment Python executables and the Tailscale subnet.
netsh advfirewall firewall add rule name="%UDP_RULE_W%" dir=in action=allow protocol=UDP program="%PYTHONW%" remoteip=100.64.0.0/10
if errorlevel 1 goto :failed

netsh advfirewall firewall add rule name="%UDP_RULE_C%" dir=in action=allow protocol=UDP program="%PYTHON%" remoteip=100.64.0.0/10
if errorlevel 1 goto :failed

echo.
echo [OK] ExePilot firewall rules installed:
echo   TCP 5201 from Tailscale
echo   WebRTC UDP to pythonw.exe / python.exe from Tailscale
pause
exit /b 0

:failed
echo.
echo [ERROR] Failed to add firewall rules. Run this BAT as Administrator.
pause
exit /b 1
