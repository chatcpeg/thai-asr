@echo off
rem ThaiASR.bat - Thai speech-to-text (OpenThai2.1, CPU). See README.md.
rem   drop audio/video files or folders on this file -> <name>_(Thai word for transcript).txt beside each file
rem   double-click -> drag files into the window
rem   ThaiASR.bat clip.mp4 --format txt,srt,json --times
rem Python: THAI_ASR_PY, else .venv next to this file (install.bat makes it), else the author's PC venv.
rem Set THAI_ASR_NOPAUSE=1 to never wait for a key at the end.
setlocal
chcp 65001 >nul <nul
set "PYTHONUTF8=1"
set "PYTHONNOUSERSITE=1"
set "PY=%~dp0.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=D:\Comfy-Desktop\ComfyUI-Shared\output\openthai-asr\venv\Scripts\python.exe"
if defined THAI_ASR_PY set "PY=%THAI_ASR_PY%"
if not exist "%PY%" goto :nopy
"%PY%" -s "%~dp0thai_asr.py" %*
set "RC=%ERRORLEVEL%"
if not defined THAI_ASR_NOPAUSE pause
endlocal & exit /b %RC%
:nopy
echo [ERROR] Python with faster-whisper not found.
echo         Run install.bat once (makes .venv and downloads the model), or set THAI_ASR_PY=path\to\python.exe
if not defined THAI_ASR_NOPAUSE pause
endlocal & exit /b 3
