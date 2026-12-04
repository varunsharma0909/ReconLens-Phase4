@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Python environment not found. Run START_RECONLENS_WINDOWS.bat once first.
  pause
  exit /b 1
)
echo Starting ReconLens Phase 3 worker. This window must stay open.
".venv\Scripts\python.exe" worker.py
if errorlevel 1 (
  echo Worker stopped with an error. Check Docker services and .env.
  pause
  exit /b 1
)
pause
