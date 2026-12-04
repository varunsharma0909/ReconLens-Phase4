"""Configure loopback-only Docker development PostgreSQL/Redis in the .env file.

This only runs on explicit request. It refuses to overwrite a non-local URL.
It never changes existing SECRET_KEY, authorization, API keys, or credentials.
"""
from __future__ import annotations

from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
ENV = ROOT / ".env"
CONFIG = {
    "DATABASE_URL": "postgresql://reconlens:reconlens-local-dev-only@127.0.0.1:5433/reconlens",
    "REDIS_URL": "redis://127.0.0.1:6380/0",
    "ASYNC_SCANS_ENABLED": "true",
    "SESSION_COOKIE_SECURE": "false",
    "TRUST_PROXY_HEADERS": "false",
    "ALLOW_LIVE_MODE": "false",
}


def main():
    if not ENV.is_file():
        raise SystemExit("Run 'python prepare_local_env.py' from the project folder first.")
    lines = ENV.read_text(encoding="utf-8").splitlines()
    entries = {}
    for line in lines:
        if "=" in line and not line.lstrip().startswith("#"):
            key, val = line.split("=", 1)
            entries[key.strip()] = val.strip()
    for key in ("DATABASE_URL", "REDIS_URL"):
        existing = entries.get(key, "")
        if existing:
            host = urlparse(existing).hostname
            if host not in ("localhost", "127.0.0.1", "::1"):
                raise SystemExit(
                    f"Refusing to replace remote {key}. Back up your .env and choose a test project."
                )
    lines = [line for line in lines if not any(
        line.strip().startswith(key + "=") for key in CONFIG
    )]
    lines.extend(f"{key}={value}" for key, value in CONFIG.items())
    ENV.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print("Phase 3 local development is configured for localhost PostgreSQL + Redis.")
    print("Never commit .env or a ZIP containing real secrets or scan databases to GitHub.")


if __name__ == "__main__":
    main()
