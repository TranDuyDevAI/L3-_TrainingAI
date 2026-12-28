@echo off
cd /d "%~dp0"
if exist data\agents320\STOP (
  echo Paused. Rename data\agents320\STOP before resuming.
  pause
  exit /b 1
)
echo See data\agents320\status.json and trial logs. Keep this window open.
".venv\Scripts\python.exe" -B -u training\autotune.py --agents
if errorlevel 1 pause
