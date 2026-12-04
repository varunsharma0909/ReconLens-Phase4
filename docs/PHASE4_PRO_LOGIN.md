# Phase 4 — Professional Login Interface

This UI refresh is based on the Phase 4 ReconLens dashboard visual style. It changes only the login experience and leaves scan collectors, reports, queues, database schemas and account provisioning unchanged.

## Included

- Brand-consistent white top bar, red/black hero, IBM Plex Mono labels, Red Hat Display headline and dark sign-in panel.
- Responsive desktop/mobile login and an accessible User/Admin role choice.
- **User login** authenticates accounts stored with the existing `analyst` role.
- **Admin login** authenticates accounts stored with the existing `admin` role.
- The Flask server verifies the selected access type against the role stored in the database. Selecting “Admin login” never grants admin privileges.
- Password show/hide, form validation, CSRF protection, same `POST /login` endpoint and existing Flask-Limiter controls are preserved.
- Legacy integrations posting username/password/CSRF without `login_role` still use the existing login behavior.

## Apply to an existing Phase 4 VS Code project

1. Make a backup of your existing source and `.env`. Stop the web application and worker.
2. Extract `ReconLens-Phase4-Professional-Login-Patch.zip` into your existing project directory using **Expand-Archive -Force**, preserving paths.
3. Activate your virtual environment and run:

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests\test_login_redesign.py tests\test_team_security.py
.\.venv\Scripts\python.exe -m pytest -q
```

4. Restart Flask:

```powershell
.\.venv\Scripts\python.exe app.py
```

5. Visit `http://127.0.0.1:5000/login`. Select User login for an `analyst` account or Admin login for an `admin` account.

## Notes

- Account creation remains administrator-only via the Flask CLI; this does not introduce public sign-up or password recovery.
- Both roles sign into the same ReconLens dashboard. Data/API permissions continue to be enforced on the server using the account's real role.
- The original Phase 4 archive remains unchanged. Do not apply the login patch to Phase 5 without reviewing and merging the newer auth/tenant changes.

## Clean ZIP / SECRET_KEY setup fix

A GitHub-ready source ZIP intentionally does not contain `.env`, `.venv`, API keys
or local databases. Use `START_RECONLENS_WINDOWS.bat` for first-time setup.
Direct `python app.py` now also initializes a unique **persistent local** key
before importing configuration. Production Gunicorn / Flask CLI remain
fail-closed until `SECRET_KEY` is configured explicitly. `setup.bat`,
`run.bat`, and `run_tests.bat` have been aligned on `.venv`.

For manual VS Code setup:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe prepare_local_env.py
.\.venv\Scripts\python.exe -m flask --app app:create_app check-local-admin
.\.venv\Scripts\python.exe app.py
```

This is Phase 4 plus the professional User/Admin login, not a Phase 5
multi-tenant or verified-domain release.
