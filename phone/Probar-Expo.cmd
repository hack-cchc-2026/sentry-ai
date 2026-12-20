@echo off
cd /d "%~dp0"
echo Solo en Wi-Fi de confianza. Expo Go SDK 58. Ctrl+C para finalizar.
set EXPO_OFFLINE=1
call node_modules\.bin\expo.cmd start --go --lan
if errorlevel 1 pause
