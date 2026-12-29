@echo off
setlocal
cd /d "%~dp0"
set "PY=%LOCALAPPDATA%\SoriVoice\Python311\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" models.py || exit /b 1
"%PY%" app.py
