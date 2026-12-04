# ReconLens — VS Code setup reference (Phase 4 source)

> **Phase 4 note:** This ZIP also contains the Phase 4 security checks and updated User/Admin login. For current setup and tests, read [README.md](README.md) and [docs/PHASE4_FINAL_RELEASE.md](docs/PHASE4_FINAL_RELEASE.md). The GitHub-ready archive contains no `.env`; the launcher generates it locally.


This archive was generated **from the ZIP supplied in the conversation**, not
from a GitHub branch. It is a single-layer ZIP and includes all source files,
images, tests and scripts. The `.env` inside is **for local HTTP testing only**;
its unique `SECRET_KEY` is generated automatically on first launch.

## First step — open in VS Code and run

1. Extract this ZIP to a new folder, then use **File → Open Folder** on the
   folder containing `app.py`.
2. In the integrated PowerShell terminal, check Python:

   ```powershell
   py -0p
   ```

3. For basic testing without Docker, run:

   ```powershell
   .\START_RECONLENS_WINDOWS.bat
   ```

   Or double-click `START_RECONLENS_WINDOWS.bat` from File Explorer.
4. Open <http://127.0.0.1:5000/login> and create/sign in to your admin account.
5. After testing, use Ctrl+C to stop the web server.

## Test the actual Phase 3 Redis queue and RQ worker

See [`docs/PHASE3_LOCAL_TESTING.md`](docs/PHASE3_LOCAL_TESTING.md) for
copy-paste PowerShell commands using Docker Desktop, Python 3.12 and two
terminals (web + worker).

**Never upload the `.env` file or a real scan database to a public repository.**
When you finish editing and testing, create a safe GitHub-upload ZIP by running:

```powershell
.\.venv\Scripts\python.exe scripts\export_clean_zip.py
```

The resulting `ReconLens-GitHub-Ready.zip` excludes secrets, local databases,
logs and virtual environments. It is a source archive, not a runnable executable;
Python and dependencies are still required.

## Known verification boundary

The Python/JS/YAML syntax and ZIP structure were checked when this working
copy was built. Complete Flask tests and actual RQ/PostgreSQL/Redis integration
must be run in VS Code / GitHub Actions with their dependencies installed.
