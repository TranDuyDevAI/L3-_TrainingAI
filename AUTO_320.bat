@echo off
cd /d "%~dp0"
if exist data\auto320\STOP (
  echo Paused. Rename data\auto320\STOP before resuming.
  pause
  exit /b 1
)
echo See data\auto320\status.json and trial logs. Keep this window open.
".venv\Scripts\python.exe" -B -u training\autotune.py
if errorlevel 1 pause
