@echo off
cd /d "%~dp0"
echo Solo en Wi-Fi de confianza. Datos ficticios. Ctrl+C para finalizar.
node pilot.cjs
if errorlevel 1 pause
