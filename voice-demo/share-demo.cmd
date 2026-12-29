@echo off
setlocal
cd /d "%~dp0"
set "CF=%LOCALAPPDATA%\SoriVoice\cloudflared.exe"
if not exist "%CF%" set "CF=cloudflared"
curl.exe --fail --silent http://127.0.0.1:7861/api/health || exit /b 1
echo.
if exist "%~dp0..\tunnel\launch.cmd" (
    call "%~dp0..\tunnel\launch.cmd"
    exit /b
)
"%CF%" tunnel --url http://127.0.0.1:7861
