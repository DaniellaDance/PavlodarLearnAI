@echo off
chcp 65001 >nul
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python is not installed or not in PATH.
  pause
  exit /b 1
)
python --version
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo Failed to install dependencies.
  pause
  exit /b 1
)
python -m uvicorn app.server:app --host 127.0.0.1 --port 8765
pause
