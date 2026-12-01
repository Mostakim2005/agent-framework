@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0sync-all.ps1" -Extract
echo.
pause
