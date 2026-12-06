@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Алдымен start.cmd файлын іске қосып, Python ортасын орнатыңыз.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -B database_start.py
set "database_status=%ERRORLEVEL%"
if not "%database_status%"=="0" pause
exit /b %database_status%
