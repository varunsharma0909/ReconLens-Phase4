"""Opt-in LOCAL setup: persist a unique Flask secret in a git-ignored .env.

Run ``python prepare_local_env.py`` or use the Windows launcher. Importing this
module does not write a file. Production WSGI/Flask CLI do not call this helper.
"""
from __future__ import annotations

import secrets
from pathlib import Path


def prepare_local_env(root: Path | None = None) -> Path:
    """Create/repair local secrets without overwriting configured secrets.

    Defaults are suitable ONLY for localhost HTTP testing. Existing explicit
    secure-cookie and provider/DB settings are preserved.
    """
    base = Path(root) if root is not None else Path(__file__).resolve().parent
    env = base / ".env"

    if env.exists():
        lines = env.read_text(encoding="utf-8-sig").splitlines()
    else:
        lines = [
            "# Local development only. Never commit this file.",
            "SESSION_COOKIE_SECURE=false",
            "ALLOW_LIVE_MODE=false",
            "ASYNC_SCANS_ENABLED=false",
        ]

    values = {}
    for line in lines:
        stripped = line.strip()
        if "=" in stripped and not stripped.startswith("#"):
            name, value = stripped.split("=", 1)
            values[name.strip()] = value.strip()

    # Never replace a configured secret during routine starts. Generate a new
    # secret only when absent or exactly the known unsafe template placeholder.
    existing = values.get("SECRET_KEY", "")
    if not existing or existing == "change-me-to-a-long-random-string":
        lines = [line for line in lines if not line.strip().startswith("SECRET_KEY=")]
        lines.append("SECRET_KEY=" + secrets.token_hex(32))

    # A brand-new local file is HTTP-compatible; do not silently weaken an
    # existing environment's SESSION_COOKIE_SECURE=true configuration.
    if "SESSION_COOKIE_SECURE" not in values:
        lines.append("SESSION_COOKIE_SECURE=false")
    if "ALLOW_LIVE_MODE" not in values:
        lines.append("ALLOW_LIVE_MODE=false")
    if "ASYNC_SCANS_ENABLED" not in values:
        lines.append("ASYNC_SCANS_ENABLED=false")

    env.write_text("\n".join(lines) + "\n", encoding="utf-8")
    try:
        env.chmod(0o600)
    except OSError:
        pass  # Windows permissions are managed by the filesystem/account.
    print("Local .env ready. A stable secret was generated only if missing.")
    return env


if __name__ == "__main__":
    prepare_local_env()
