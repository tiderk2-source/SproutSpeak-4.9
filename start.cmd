@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
if exist ".venv\Scripts\python.exe" goto environment_ready
py -3.12 -m venv .venv
if errorlevel 1 goto python_missing
:environment_ready
".venv\Scripts\python.exe" -B -c "import sys; sys.exit(0 if sys.version_info[:2] == (3, 12) else 1)"
if errorlevel 1 goto python_missing
".venv\Scripts\python.exe" -B -c "import PySide6, psycopg, faster_whisper, sounddevice, edge_tts" >nul 2>&1
if errorlevel 1 (
    echo Кітапханалар орнатылуда. Интернет байланысы қажет.
    ".venv\Scripts\python.exe" -m pip install --timeout 90 --retries 5 -r requirements-lock.txt
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -B database_start.py
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -B main.py
if errorlevel 1 goto failed
exit /b 0
:python_missing
echo Python 3.12 ортасы қажет. README.md ішіндегі орнату қадамдарын орындаңыз.
echo Бар виртуалды орта автоматты түрде жойылмайды.
goto failed
:failed
echo Іске қосу аяқталмады. Жоғарыдағы қатені тексеріңіз.
pause
exit /b 1
