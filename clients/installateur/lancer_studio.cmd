@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Executez preparer_studio.cmd avant le premier lancement.
 pause
 exit /b 1
)
set GRADIO_ANALYTICS_ENABLED=False
".venv\Scripts\python.exe" scripts\interface_studio.py
if errorlevel 1 pause
