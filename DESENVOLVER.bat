@echo off
cd /d "%~dp0"
set "FLET_APP_STORAGE_DATA=%~dp0.local-data"
".venv-build\Scripts\flet.exe" run src/main.py --recursive
if errorlevel 1 pause
