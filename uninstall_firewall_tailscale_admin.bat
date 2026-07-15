@echo off
setlocal
netsh advfirewall firewall delete rule name="ExePilot Tailscale TCP 5201"
netsh advfirewall firewall delete rule name="ExePilot Tailscale WebRTC UDP pythonw"
netsh advfirewall firewall delete rule name="ExePilot Tailscale WebRTC UDP python"
netsh advfirewall firewall delete rule name="ExePilot Tailscale 5201"
pause
