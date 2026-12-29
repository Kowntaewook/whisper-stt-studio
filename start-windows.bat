@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>&1
if errorlevel 1 (
  echo Python Launcher was not found. Install Python 3.11 x64 from python.org, then run this file again.
  pause
  exit /b 1
)

py -3.11 -c "import sys; print(sys.version)" >nul 2>&1
if errorlevel 1 (
  echo Python 3.11 x64 was not found. Install it from python.org, then run this file again.
  pause
  exit /b 1
)

where nvidia-smi >nul 2>&1
if errorlevel 1 (
  echo NVIDIA driver tools were not found. Install the NVIDIA driver for the A4000, then run this file again.
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo Creating the local Python environment...
  py -3.11 -m venv .venv
  if errorlevel 1 goto failed
)

echo Installing or updating the local STT server packages...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install -r requirements-windows.txt
if errorlevel 1 goto failed

echo Starting the Windows A4000 STT server. The first launch downloads Whisper Large v3 into the models folder.
".venv\Scripts\python.exe" server.py
if errorlevel 1 goto failed
exit /b 0

:failed
echo.
echo The STT server did not start. Review the message above, then try again.
pause
exit /b 1
