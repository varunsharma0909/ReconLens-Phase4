@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Local environment missing. Running first-time setup...
  call setup.bat
  if errorlevel 1 goto :failed
)
".venv\Scripts\python.exe" prepare_local_env.py
if errorlevel 1 goto :failed
".venv\Scripts\python.exe" -m flask --app app:create_app check-local-admin
if errorlevel 1 goto :failed
echo ReconLens Phase 4: http://127.0.0.1:5000/login
echo Press Ctrl+C to stop.
".venv\Scripts\python.exe" app.py
pause
exit /b 0
:failed
echo Failed to start ReconLens. Review the error above.
pause
exit /b 1
