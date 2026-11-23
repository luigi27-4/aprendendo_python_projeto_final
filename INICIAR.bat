@echo off
cd /d "%~dp0"
set "FLET_APP_STORAGE_DATA=%~dp0.local-data"
if not exist ".venv-build\Scripts\python.exe" (
  echo Ambiente Python nao encontrado. Execute INSTALAR_DEPENDENCIAS.bat.
  pause
  exit /b 1
)
".venv-build\Scripts\python.exe" main.py
if errorlevel 1 pause
