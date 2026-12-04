@echo off
setlocal
cd /d "%~dp0"
echo === ReconLens Phase 4 - First-time Windows setup ===
where py >nul 2>nul
if errorlevel 1 (
  set "PYTHON=python"
) else (
  py -3.12 --version >nul 2>nul
  if errorlevel 1 (
    set "PYTHON=py -3"
  ) else (
    set "PYTHON=py -3.12"
  )
)
if not exist ".venv\Scripts\python.exe" (
  %PYTHON% -m venv .venv
  if errorlevel 1 goto :failed
)
".venv\Scripts\python.exe" prepare_local_env.py
if errorlevel 1 goto :failed
".venv\Scripts\python.exe" -m pip install -r requirements-dev.txt
if errorlevel 1 goto :failed
".venv\Scripts\python.exe" -m flask --app app:create_app check-local-admin
if errorlevel 1 goto :failed
echo.
echo Setup complete. Run run.bat or START_RECONLENS_WINDOWS.bat.
exit /b 0
:failed
echo Setup failed. Review the error above.
exit /b 1
