@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" scripts\export_clean_zip.py
) else (
  py -3 scripts\export_clean_zip.py
)
pause
