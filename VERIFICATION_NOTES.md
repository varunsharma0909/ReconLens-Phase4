# Verification notes for the uploaded-ZIP working copy

Date: 2026-12-04

## Completed locally

- Extracted both layers of the original nested ZIP and inspected the actual source.
- Changed the source in this working copy (not the GitHub repository).
- Python source compiled via `python -m compileall -q .`.
- JavaScript scan form syntax checked via `node --check static/js/scan_form.js`.
- Render, Docker Compose, and GitHub Actions YAML parsed.
- SQLite schema, migration step, and duplicate `job_id` rejection smoke-tested.
- Local Phase 3 environment setup script tested with an isolated temp `.env`.
- The environment setup script refused to overwrite a remote database URL, as intended.
- The final ZIP is checked with `zipfile.testzip()` and expected-file assertions.

## Not completed in this sandbox

Full Flask pytest execution and real RQ/PostgreSQL/Redis end-to-end execution.
Dependencies and PostgreSQL/Redis services are not installed here; package
installation could not reach PyPI. The VS Code test instructions therefore
remain part of the acceptance test before calling Phase 3 complete.

## Safe development defaults

The included `.env` has no SECRET_KEY until the local launcher generates one.
`ASYNC_SCANS_ENABLED` defaults to false for local SQLite testing. A separate,
explicit script configures the local-only Docker services for real background scans.

## Important

Do not publish `.env`, `.venv`, SQLite databases, or private logs. Use
`BUILD_GITHUB_ZIP.bat` / `scripts/export_clean_zip.py` before sharing source code.
