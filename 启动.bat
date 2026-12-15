@echo off
chcp 65001 >nul
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo.
  echo Python not found. Install Python 3 from python.org, tick "Add python.exe to PATH",
  echo then run this file again.
  echo.
  pause
  exit /b 1
)
python server.py
pause