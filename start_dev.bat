@echo off
REM Double-click: starts Docker, the backend, an emulator and the app.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0infra\start_dev.ps1"
