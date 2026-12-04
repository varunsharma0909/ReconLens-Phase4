# ReconLens Phase 3 — VS Code and Windows test guide

## Option A — quick test, no Docker or PostgreSQL

Extract the folder, open it in VS Code, then double-click `START_RECONLENS_WINDOWS.bat`.
The application uses its existing synchronous SQLite mode by default. This tests Phase 1/2
compatibility, not the Redis/RQ worker.

## Option B — real background scans on Windows

Prerequisites: **Python 3.12**, Docker Desktop with the Linux container engine running,
PowerShell and a free internet connection for initial pip/Docker image downloads.

Open a PowerShell terminal in the project folder containing `app.py`:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe prepare_local_env.py
.\.venv\Scripts\python.exe scripts/setup_phase3_local.py
docker compose -f docker-compose.phase3.yml up -d --wait
.\.venv\Scripts\python.exe -m flask --app app:create_app check-local-admin
.\.venv\Scripts\python.exe app.py
```

Leave the web terminal open; open a **second VS Code PowerShell terminal** in the same folder:

```powershell
.\.venv\Scripts\python.exe worker.py
```

On Windows the worker uses RQ `SimpleWorker` for single-worker development testing.
Keep it running when you submit a scan in the browser; production uses a standard
Linux worker, running in a separate Render service.

Visit `http://127.0.0.1:5000/login`, log in, and submit a fictional demo target
such as `demo-corp.test` on the Domain Intelligence page. The API returns HTTP
**202 Accepted** with a job ID, the UI shows the job status, and the worker saves
completed findings to PostgreSQL. Verify it under Scan history and open the PDF report.

Run the offline suite from another terminal:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

When finished, stop app and worker with Ctrl+C. Stop only the local containers:

```powershell
docker compose -f docker-compose.phase3.yml down
```

`down` keeps the named PostgreSQL volume and your data. Do **not** use `down -v`
unless you really want to erase your local PostgreSQL database.

## Environment and safety

* `setup_phase3_local.py` writes **local-only** database URLs to `.env`, with a
  development-only PostgreSQL password. It refuses to replace a remote URL.
* Never deploy with these development credentials or publish `.env`.
* Local mode leaves live API lookups **disabled**.
* Render requires separate paid resources for web, worker, Redis and PostgreSQL.
* Do not turn on `ASYNC_SCANS_ENABLED` unless both PostgreSQL and Redis are ready.
* Running the app without Redis/PostgreSQL uses synchronous SQLite mode.

## Common troubleshooting

* `docker: command not found` → install/start Docker Desktop or use Option A.
* `connection refused 127.0.0.1:5433` → run the Docker compose `up` command and check Docker Desktop.
* `ModuleNotFoundError: rq` → reinstall `requirements-dev.txt` into the selected `.venv`.
* Job remains `queued` → run `worker.py` in the **second** terminal.
* `SECRET_KEY` error → run `prepare_local_env.py`, then restart web and worker.
* `pytest` not recognized → use `python -m pytest` through `.venv\Scripts\python.exe`.
