@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Virtualenv not found. First run START_RECONLENS_WINDOWS.bat.
  pause
  exit /b 1
)
echo === Phase 4 local security configuration audit ===
".venv\Scripts\python.exe" scripts\phase4_security_audit.py --profile local --services
if errorlevel 1 goto :failed
echo.
echo === Phase 4 and previous regression tests ===
".venv\Scripts\python.exe" -m pytest -q
if errorlevel 1 goto :failed
echo.
echo Phase 4 checks passed. PostgreSQL/Redis integration still needs separate database test variables.
pause
exit /b 0
:failed
echo.
echo Phase 4 checks failed. Review messages above.
pause
exit /b 1
