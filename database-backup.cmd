@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -B database_backup.py
if errorlevel 1 (
  echo Backup failed. Check Docker Desktop.
  pause
  exit /b 1
)
pause
