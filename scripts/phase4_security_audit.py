"""Non-destructive Phase 4 configuration, source and packaging checks.

Use --profile local for localhost/VS Code development.
Use --profile production when reviewing a deployment environment (not a
substitute for penetration testing, secret scanning or external audit).
"""
from __future__ import annotations

import argparse
import os
import socket
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]


def env_settings():
    settings = {}
    path = ROOT / ".env"
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, value = line.split("=", 1)
                settings[key.strip()] = value.strip()
    # Shell environment variables override .env, matching python-dotenv behavior.
    settings.update(os.environ)
    return settings


def check(profile="local", services=False):
    env = env_settings()
    failures = []
    warnings = []
    passed = []

    def ok(msg):
        passed.append(msg)

    def warn(msg):
        warnings.append(msg)

    def fail(msg):
        failures.append(msg)

    required_files = (
        "app.py", "security.py", "jobs.py", "worker.py", "config.py",
        "START_RECONLENS_WINDOWS.bat", "requirements.txt", "render.yaml",
        "docker-compose.phase3.yml", "scripts/export_clean_zip.py",
    )
    for name in required_files:
        if not (ROOT / name).is_file():
            fail(f"Missing required project file: {name}")
    if not failures:
        ok("Essential application, worker and deployment files exist")

    gitignore = ROOT / ".gitignore"
    ignored = gitignore.read_text(encoding="utf-8") if gitignore.exists() else ""
    if ".env" not in ignored or "*.db" not in ignored:
        fail(".gitignore does not explicitly protect .env and SQLite databases")
    else:
        ok(".gitignore protects local secrets and database files")

    secret = env.get("SECRET_KEY", "")
    if profile == "production":
        if len(secret) < 32 or secret in ("change-me-to-a-long-random-string", "your-secret-key"):
            fail("Production SECRET_KEY must be a unique random value at least 32 characters long")
        else:
            ok("Production SECRET_KEY is populated (value not displayed)")
        if env.get("SESSION_COOKIE_SECURE", "true").lower() != "true":
            fail("Production requires SESSION_COOKIE_SECURE=true")
        else:
            ok("Secure session cookies configured")
        if env.get("ALLOW_LIVE_MODE", "false").lower() == "true":
            warn("Live lookups enabled; confirm authorization, privacy and API rate limits")
    else:
        if not (ROOT / ".env").exists():
            warn("No local .env present; launcher creates it on first run")
        if not secret:
            warn("Local SECRET_KEY is empty; run START_RECONLENS_WINDOWS.bat to generate one")
        else:
            ok("Local SECRET_KEY is populated (value not displayed)")
        if env.get("SESSION_COOKIE_SECURE", "false").lower() == "false":
            ok("Session cookies configured for local HTTP only")

    async_mode = env.get("ASYNC_SCANS_ENABLED", "false").lower() == "true"
    db_url, redis_url = env.get("DATABASE_URL", ""), env.get("REDIS_URL", "")
    if async_mode:
        if not db_url or not redis_url:
            fail("Async scans enabled without both DATABASE_URL and REDIS_URL")
        else:
            ok("Async queue has PostgreSQL and Redis connection settings")
    else:
        ok("Async mode disabled; SQLite-only local startup remains available")

    if profile == "production":
        if db_url and not db_url.startswith(("postgresql://", "postgres://")):
            fail("Production database URL should point to PostgreSQL")
        if env.get("TRUST_PROXY_HEADERS", "false").lower() == "true":
            warn("Proxy header trust requires a verified one-hop trusted reverse proxy")

    if services:
        for name, url, fallback_port in (
            ("PostgreSQL", db_url, 5433),
            ("Redis", redis_url, 6380),
        ):
            if not url:
                warn(f"{name} URL absent: connectivity check skipped")
                continue
            endpoint = urlparse(url)
            host = endpoint.hostname
            port = endpoint.port or (5432 if name == "PostgreSQL" else 6379)
            if host not in ("localhost", "127.0.0.1", "::1"):
                warn(f"{name} remote endpoint not probed by local audit")
                continue
            try:
                with socket.create_connection((host, port), timeout=3):
                    ok(f"{name} loopback TCP reachable")
            except OSError:
                fail(f"{name} localhost service unreachable at port {port}")

    for message in passed:
        print("PASS:", message)
    for message in warnings:
        print("WARN:", message)
    for message in failures:
        print("FAIL:", message)
    print(f"PHASE 4 AUDIT: {len(passed)} passed, {len(warnings)} warnings, {len(failures)} failed")
    return not failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("local", "production"), default="local")
    parser.add_argument("--services", action="store_true", help="Check localhost Redis/PostgreSQL ports")
    args = parser.parse_args()
    sys.exit(0 if check(args.profile, args.services) else 1)
