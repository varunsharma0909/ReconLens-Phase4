# ReconLens — Phase 4 release and security verification

**Status:** Phase 4 local hardening checks added. This is not a claim of production certification.

## 1. Keep the working project and private data local

Run all commands from the VS Code folder containing `app.py`:

```powershell
.\.venv\Scripts\python.exe scripts\phase4_security_audit.py --profile local --services
.\.venv\Scripts\python.exe -m pytest -q
```

The local audit only displays the presence of configuration values; it never prints private keys or DB passwords. It also checks that the PostgreSQL/Redis ports referenced in local `.env` are reachable. For production-like environments, use `--profile production` **in the production process environment**, but never paste output containing secrets into public issues.

## 2. Confirm Phase 3 delayed retry policy

Run:

```powershell
.\.venv\Scripts\python.exe -m pytest -v tests\test_phase4_readiness.py
```

The test verifies that every ReconLens RQ scan uses two retries with intervals of 30 and 120 seconds, a 180-second timeout, and limited job-result retention. This confirms the queue *configuration*; it does not execute live collector failures, elapsed timer intervals, or external API requests.

## 3. End-to-end validation (requires Docker Desktop)

Keep these running:

```powershell
docker compose -f docker-compose.phase3.yml up -d --wait
.\.venv\Scripts\python.exe app.py
```

In a separate terminal start `START_PHASE3_WORKER_WINDOWS.bat`. Test a fictional domain scan such as `demo-corp.test` and confirm it is in History, with a graph and downloadable PDF/CSV. Use the separate **disposable** test PostgreSQL database as described in `docs/PHASE3_LOCAL_TESTING.md` for integration testing. Do not run tests on the database holding real scans.

## 4. Verify local security controls

- Invalid login must not create a session; login rate limits should reject repeated attempts
- Analysts must not read, export or delete other analysts' scans
- Admin audit logs must require the admin role
- Unsafe POST/DELETE operations must require a CSRF token
- HTTPS deployment must use secure session cookies, HSTS and a trusted proxy configuration
- Live scanning must remain disabled unless target authorization and service quotas have been reviewed
- Never reuse the development `.env` or its local passwords on a public deployment

These checks supplement, but do not replace, a production security review or backups.

## 5. Safe GitHub preparation (do only after local signoff)

```powershell
.\.venv\Scripts\python.exe scripts\export_clean_zip.py
```

The exporter uses explicit source directory/file allowlists and excludes `.env`, databases and WALs, certificates/private keys, caches, logs, backups, recordings, virtual environments and other ZIPs. Inspect the resulting `ReconLens-GitHub-Ready.zip` before you upload it. Do **not** upload the VS Code working folder or a manually zipped copy of a directory containing secrets or databases.

GitHub tracks source code; a ZIP is optional unless your submission requires one. Do not push to GitHub until you choose to.

## 6. Release requirements that remain external

- Review Render plan pricing and validate its Blueprint with the actual Render account
- Confirm automated PostgreSQL backups and restoration procedure
- Confirm application HTTPS domain and real-world worker availability
- Test authentication and worker behavior under unexpected network outages
- Perform a full security audit if the service will handle real organizational users
