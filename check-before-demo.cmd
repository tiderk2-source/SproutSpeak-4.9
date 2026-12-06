@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" -B doctor.py --require-mail
set "check_status=%ERRORLEVEL%"
pause
exit /b %check_status%
