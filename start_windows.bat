@echo off
chcp 65001 >nul
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python is not installed or not in PATH.
  echo Install Python 3.8.10 for Windows 7, then try again.
  pause
  exit /b 1
)
python --version
python app.py
pause
