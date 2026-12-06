@echo off
setlocal
cd /d "%~dp0"
if exist "%~dp0dist\SoccerCatchServer.exe" (
    "%~dp0dist\SoccerCatchServer.exe" %*
    if errorlevel 1 pause
    exit /b
)
if not exist "%~dp0.venv\Scripts\python.exe" (
    echo Python setup is needed. Follow the Run on Windows instructions in README.md.
    pause
    exit /b 1
)
"%~dp0.venv\Scripts\python.exe" "%~dp0server.py" %*
if errorlevel 1 pause
