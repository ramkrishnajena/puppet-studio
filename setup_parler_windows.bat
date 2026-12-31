@echo off
rem Puppet Studio - Indic Parler voices (Rohit, Divya, Aman, Rani) setup for Windows. Uses the NVIDIA card when there is one.
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Please run start_windows.bat once first, then run this file.
  pause
  exit /b 1
)
.venv\Scripts\python setup_parler.py
pause
