@echo off
setlocal
cd /d "%~dp0"
echo EBOULE STUDIO - preparation du socle local
where py >nul 2>&1 || goto :missing
py -3.11 -c "import sys; assert sys.version_info[:2]==(3,11)" || goto :missing
where ffmpeg >nul 2>&1 || goto :missing
where ffprobe >nul 2>&1 || goto :missing
echo Ce programme installe les bibliotheques Python du socle. Internet requis au premier demarrage.
echo Aucun modele IA, compte commercial ou paiement ne sera active.
choice /M "Autoriser cette installation"
if errorlevel 2 exit /b 0
if not exist ".venv\Scripts\python.exe" py -3.11 -m venv .venv || goto :failed
".venv\Scripts\python.exe" -m pip install -r requirements-interface.txt -r requirements-multipiste.txt || goto :failed
".venv\Scripts\python.exe" -c "import gradio, opentimelineio, numpy, PIL" || goto :failed
echo Preparation terminee. Ouvrez lancer_studio.cmd.
pause
exit /b 0
:missing
echo Python 3.11 avec py launcher et FFmpeg/FFprobe dans PATH sont requis.
echo Installez ces composants officiels puis relancez ce fichier.
pause
exit /b 1
:failed
echo Installation incomplete. Relancez apres avoir corrige le message affiche.
pause
exit /b 1
