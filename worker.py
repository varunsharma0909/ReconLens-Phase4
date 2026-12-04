"""Run the dedicated RQ scan worker for PostgreSQL + Redis deployments.

Production (Render/Linux): python worker.py
Windows development (Docker-hosted PostgreSQL/Redis): python worker.py
The Windows path uses SimpleWorker because standard RQ Worker uses os.fork().
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path

from dotenv import load_dotenv
from redis import Redis
from rq import Queue, SimpleWorker, Worker

# A standalone worker must read the same local .env as the web app.
load_dotenv(Path(__file__).resolve().parent / ".env")


def main():
    parser = argparse.ArgumentParser(description="ReconLens background scan worker")
    parser.add_argument("--burst", action="store_true", help="Process existing jobs then exit")
    args = parser.parse_args()

    redis_url = os.environ.get("REDIS_URL", "").strip()
    database_url = os.environ.get("DATABASE_URL", "").strip()
    if not redis_url or not database_url:
        raise SystemExit("Worker requires REDIS_URL and DATABASE_URL in the environment or .env")
    if not os.environ.get("SECRET_KEY", "").strip():
        raise SystemExit("Worker requires a stable SECRET_KEY in the environment or .env")

    connection = Redis.from_url(redis_url, socket_connect_timeout=5)
    connection.ping()  # Fail early if Redis is not reachable.
    queue = Queue("reconlens-scans", connection=connection)
    worker_class = SimpleWorker if os.name == "nt" else Worker
    if os.name == "nt":
        print("Windows development: using RQ SimpleWorker (run one worker only).", flush=True)
    print("ReconLens worker connected and listening on reconlens-scans", flush=True)
    worker_class([queue], connection=connection).work(burst=args.burst, with_scheduler=not args.burst)


if __name__ == "__main__":
    main()
