@echo off
rem Puppet Studio - optional custom voices (voice copy) setup for Windows with an NVIDIA card.
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Please run start_windows.bat once first, then run this file.
  pause
  exit /b 1
)
echo Installing custom voice tools. This is a big download ^(about 3 GB^) and takes a while...
.venv\Scripts\python -m pip install "torch==2.6.0; python_version < '3.14'" "torchaudio==2.6.0; python_version < '3.14'" "torch==2.9.1; python_version >= '3.14'" "torchaudio==2.9.1; python_version >= '3.14'" --index-url https://download.pytorch.org/whl/cu126 || ( echo Install failed. & pause & exit /b 1 )
.venv\Scripts\python -m pip install chatterbox-tts "setuptools<81" || ( echo Install failed. & pause & exit /b 1 )
.venv\Scripts\python -c "import torch;print('NVIDIA card found:',torch.cuda.is_available())"
echo Done. Start Puppet Studio again with start_windows.bat
pause
