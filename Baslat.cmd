@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
  echo Python ortami bulunamadi. README.md icindeki kurulum adimlarini tamamla.
  pause
  exit /b 1
)
start "" "%~dp0.venv\Scripts\pythonw.exe" -s -B -X utf8 "%~dp0app.py"
