@echo off
setlocal

set RULE_NAME=ExePilot Tailscale 5201
set PORT=5201

netsh advfirewall firewall add rule name="%RULE_NAME%" dir=in action=allow protocol=TCP localport=%PORT% remoteip=100.64.0.0/10
if errorlevel 1 (
    echo [ERROR] Failed to add firewall rule. Please run this bat as Administrator.
    pause
    exit /b 1
)

echo Firewall rule added: %RULE_NAME%
pause
