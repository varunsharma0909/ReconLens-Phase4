# ReconLens Phase 4 — GitHub-ready source release

This is the **Phase 4 codebase**, including the dashboard-matched professional
User/Admin sign-in page, not the Phase 5 multi-organization/domain-ownership
upgrade. The login role selector is checked against the account's stored role;
changing it does not grant privileges.

## First-time Windows start

1. Extract the ZIP and open the `ReconLens` directory in VS Code.
2. Double-click `START_RECONLENS_WINDOWS.bat`, or run it in PowerShell.
   It creates `.venv`, installs the dependencies, generates a **persistent**
   unique local `SECRET_KEY` inside `.env`, and prompts for the initial admin.
3. Open http://127.0.0.1:5000/login after Flask starts.
4. To use a manual VS Code command after installation: `python app.py`.
   Direct local startup initializes `.env` if missing; WSGI/production/Flask CLI
   require a configured key and do not auto-generate one.
5. Run tests from PowerShell:

   ```powershell
   .\.venv\Scripts\python.exe -m pytest -q tests\test_login_redesign.py tests\test_team_security.py tests\test_local_bootstrap.py
   .\.venv\Scripts\python.exe -m pytest -q
   ```

## Source packaging

The ZIP intentionally does **not** contain `.env`, secret API keys,
`.venv`, PostgreSQL/SQLite data, private logs, or cache files.
Run `BUILD_GITHUB_ZIP.bat` to create a fresh source archive from your
own tested working directory. Upload the extracted source files to GitHub,
not runtime secrets. `.env.example` is a template with blank keys.

## Acceptance and scope

- Previously reported by the Windows user: 168 regular tests passed,
  2 optional integration tests skipped; PostgreSQL/Redis integration passed
  separately, and seven local security-audit checks passed.
- This corrected ZIP was checked for Python syntax, environment bootstrap
  stability, preservation of explicitly configured cookie/DB settings,
  archive integrity and excluded sensitive files.
- Full Flask/UI tests on **this corrected ZIP** are not yet verified in the
  artifact build environment. Run them in your Windows `.venv` before release.
- Production hosting still requires explicit secure credentials, HTTPS,
  commercial third-party API licensing review and production-specific hardening.
