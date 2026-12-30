@echo off
rem Puppet Studio - Windows start. Double-click this file.
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo First start: setting up ^(one time, needs internet^)...
  py -3 -m venv .venv 2>nul || python -m venv .venv
)
if not exist .venv\Scripts\python.exe (
  echo Python 3 is needed. Install it from https://www.python.org/downloads/ ^(tick "Add python.exe to PATH"^) and try again.
  pause
  exit /b 1
)
if not exist .venv\installed.txt (
  .venv\Scripts\python -m pip install --upgrade pip
  .venv\Scripts\python -m pip install -r requirements.txt || ( echo Install failed. & pause & exit /b 1 )
  echo ok> .venv\installed.txt
)
.venv\Scripts\python run.py
pause
