@echo off
rem install.bat - one-time setup for ThaiASR on Windows:
rem   1. .venv next to this file with the packages in requirements.txt
rem   2. torch (CPU) + transformers, only to convert the model
rem   3. setup_model.py: download OpenThai2.1 (~3.2 GB) and convert it to .\model (~1.6 GB)
rem Needs Python 3.10-3.12 (python.org) and internet. Takes 10-30 minutes depending on the connection.
setlocal
chcp 65001 >nul <nul
set "PYTHONUTF8=1"
set "PYTHONNOUSERSITE=1"
cd /d "%~dp0"
set "VPY=%~dp0.venv\Scripts\python.exe"
if exist "%VPY%" goto :packages
set "BASE="
for %%V in (3.12 3.11 3.10) do if not defined BASE py -%%V -c "1" >nul 2>nul && set "BASE=py -%%V"
if not defined BASE python -c "import sys; sys.exit(0 if (3,10) <= sys.version_info[:2] <= (3,12) else 1)" >nul 2>nul && set "BASE=python"
if not defined BASE goto :nobase
echo [1/3] creating .venv with %BASE% ...
%BASE% -m venv .venv || goto :fail
:packages
echo [2/3] installing packages ...
"%VPY%" -m pip install --upgrade pip >nul
"%VPY%" -m pip install -r requirements-model.txt || goto :fail
echo [3/3] downloading + converting the model ...
"%VPY%" -s setup_model.py || goto :fail
echo.
echo Done. Drag audio/video files onto ThaiASR.bat
echo (optional) free ~1 GB: "%VPY%" -m pip uninstall -y torch transformers
if not defined THAI_ASR_NOPAUSE pause
endlocal & exit /b 0
:nobase
echo [ERROR] Python 3.10-3.12 not found. Install it from https://www.python.org/downloads/ then run this again.
if not defined THAI_ASR_NOPAUSE pause
endlocal & exit /b 3
:fail
echo [ERROR] setup stopped - see the message above. Run install.bat again to retry.
if not defined THAI_ASR_NOPAUSE pause
endlocal & exit /b 1
