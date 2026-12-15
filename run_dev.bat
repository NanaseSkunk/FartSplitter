@echo off
setlocal
cd /d "%~dp0"
if exist .venv\Scripts\pythonw.exe (
  start "" .venv\Scripts\pythonw.exe fart_splitter_gui.py
  exit /b 0
)
echo .venv was not found. Run build_windows.bat once first.
pause
exit /b 1
