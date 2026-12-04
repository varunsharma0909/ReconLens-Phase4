"""Safely package the ReconLens source tree for uploading to GitHub.

This is a source-code archive, not a dump of the running development machine.
Only explicit project directories and root files are permitted. Any local
credentials, databases, virtual environments, recordings, caches and other
ZIPs remain on the developer's computer.
"""
from __future__ import annotations

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "ReconLens-GitHub-Ready.zip"

SOURCE_DIRS = {
    ".github", "collectors", "database", "docs", "routes", "scripts",
    "services", "static", "templates", "tests",
}
ROOT_FILES = {
    ".dockerignore", ".env.example", ".gitignore", "app.py",
    "BUILD_GITHUB_ZIP.bat", "Dockerfile", "LICENSE", "README.md",
    "START_HERE_PHASE3.md", "START_PHASE3_WORKER_WINDOWS.bat",
    "START_PHASE4_CHECKS_WINDOWS.bat", "START_RECONLENS_WINDOWS.bat",
    "VERIFICATION_NOTES.md", "config.py", "docker-compose.phase3.yml",
    "extensions.py", "jobs.py", "prepare_local_env.py", "render.yaml",
    "requirements-dev.txt", "requirements.txt", "run.bat", "run_tests.bat",
    "security.py", "setup.bat", "worker.py",
}
SKIP_DIRS = {
    ".git", ".venv", "venv", "__pycache__", ".pytest_cache",
    "logs", ".idea", ".vscode", "node_modules", "data", "private",
    "secrets", "recordings", "backups", "dist", "build", ".mypy_cache",
}
SKIP_SUFFIXES = {
    ".pyc", ".db", ".sqlite", ".sqlite3", ".zip", ".log",
    ".bak", ".key", ".pem", ".p12", ".pfx", ".jks", ".keystore",
    ".env", ".wal", ".shm",
}
SKIP_NAMES = {".env", ".DS_Store", "Thumbs.db", "id_rsa", "id_ed25519"}


def include(path: Path, root: Path) -> bool:
    """True only for a source file that is safe to package."""
    relative = path.relative_to(root)
    parts = relative.parts
    if path.is_symlink() or not path.is_file():
        return False
    if any(part in SKIP_DIRS for part in parts):
        return False
    if any(part.startswith(".env") and part != ".env.example" for part in parts):
        return False
    if path.name in SKIP_NAMES or path.name.startswith("osint.db"):
        return False
    if path.suffix.lower() in SKIP_SUFFIXES or path.name.endswith((".db-wal", ".db-shm")):
        return False
    if len(parts) == 1:
        return path.name in ROOT_FILES
    return parts[0] in SOURCE_DIRS


def build_archive(root: Path = ROOT, output: Path | None = None) -> Path:
    root = root.resolve()
    output = output or (root / "ReconLens-GitHub-Ready.zip")
    with ZipFile(output, "w", compression=ZIP_DEFLATED, compresslevel=6) as archive:
        for path in sorted(root.rglob("*")):
            if include(path, root) and path.resolve() != output.resolve():
                archive.write(path, arcname="ReconLens/" + path.relative_to(root).as_posix())
    with ZipFile(output) as check:
        if check.testzip() is not None:
            raise RuntimeError("ZIP integrity check failed")
        names = check.namelist()
        assert "ReconLens/app.py" in names
        assert "ReconLens/.env.example" in names
        assert "ReconLens/START_RECONLENS_WINDOWS.bat" in names
        assert all(not name.endswith("/.env") for name in names)
    return output


if __name__ == "__main__":
    result = build_archive()
    print(f"Created {result.name} ({result.stat().st_size:,} bytes)")
    print("Source files only. No .env, local databases, API keys, private files or virtualenv.")
