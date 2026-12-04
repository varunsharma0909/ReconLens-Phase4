"""Phase 2 live integration tests, run only with disposable PostgreSQL and Redis."""
import os
from datetime import datetime, timezone

import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from database.db import get_db


@pytest.mark.skipif(not os.getenv("PG_TEST_URL"), reason="PG_TEST_URL not configured")
def test_postgres_persistence_security_and_redis():
    import redis
    url = os.environ["PG_TEST_URL"]
    cache = os.environ["REDIS_TEST_URL"]
    assert redis.from_url(cache, socket_connect_timeout=3).ping()
    settings = {
        "TESTING": True,
        "AUTH_TEST_BYPASS": False,
        "SECRET_KEY": "ci-test-secret-not-for-production",
        "SESSION_COOKIE_SECURE": False,
        "DATABASE_URL": url,
        "REDIS_URL": cache,
        "RATELIMIT_STORAGE_URI": cache,
        "SCAN_RATE_LIMIT": "1000 per minute",
        "DEFAULT_RATE_LIMIT": "1000 per hour",
    }
    app = create_app(settings)
    with app.app_context():
        db = get_db()
        db.execute(
            "INSERT INTO users(username,password_hash,role,created_at) VALUES(?,?,?,?)",
            ("phase2admin", generate_password_hash("long-test-password-123"), "admin",
             datetime.now(timezone.utc).isoformat()),
        )
        db.commit()
    client = app.test_client()
    assert client.get("/api/scans").status_code == 401
    assert client.get("/login").status_code == 200
    # Actual rate-limit requests must write counters into Redis.
    assert redis.from_url(cache).dbsize() > 0
    with client.session_transaction() as state:
        token = state["csrf_token"]
    assert client.post("/login", data={
        "username": "phase2admin",
        "password": "long-test-password-123",
        "csrf_token": token,
    }).status_code == 302
    with client.session_transaction() as state:
        token = state["csrf_token"]
    response = client.post("/api/scan/domain",
        json={"target": "demo-corp.test", "mode": "demo"},
        headers={"X-CSRF-Token": token})
    assert response.status_code == 201, response.get_data(as_text=True)[:500]
    scan_id = response.get_json()["scan"]["id"]
    assert scan_id > 0
    row = client.get(f"/api/scans/{scan_id}")
    assert row.status_code == 200
    assert row.get_json()["scan"]["target"] == "demo-corp.test"
    assert row.get_json()["scan"]["findings"]
    stats = client.get("/api/stats").get_json()["stats"]
    assert stats["total_scans"] == 1

    app2 = create_app(settings)
    with app2.app_context():
        from database.db import get_scan
        stored = get_scan(scan_id)
        assert stored["target"] == "demo-corp.test"
        assert stored["owner_id"] is not None
    assert client.post("/logout", headers={"X-CSRF-Token": token}).status_code == 302
    assert client.get("/api/scans").status_code == 401


@pytest.mark.skipif(not os.getenv("PG_TEST_URL"), reason="PG_TEST_URL not configured")
def test_phase3_redis_rq_job_owner_and_postgres_scan():
    """Start a real queued RQ demo scan, execute one job, and check owner isolation."""
    import uuid
    from redis import Redis
    from rq import Queue, SimpleWorker

    db_url = os.environ["PG_TEST_URL"]
    redis_url = os.environ["REDIS_TEST_URL"]
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "phase3-local-test-only-secret",
        "AUTH_TEST_BYPASS": False,
        "SESSION_COOKIE_SECURE": False,
        "DATABASE_URL": db_url,
        "REDIS_URL": redis_url,
        "RATELIMIT_STORAGE_URI": redis_url,
        "ASYNC_SCANS_ENABLED": True,
        "SCAN_RATE_LIMIT": "1000 per minute",
        "DEFAULT_RATE_LIMIT": "1000 per hour",
    })
    account = "rq_" + uuid.uuid4().hex[:12]
    password = "phase3-sample-password-123"
    with app.app_context():
        db = get_db()
        db.execute(
            "INSERT INTO users(username,password_hash,role,created_at) VALUES(?,?,?,?)",
            (account, generate_password_hash(password), "analyst",
             datetime.now(timezone.utc).isoformat()),
        )
        db.commit()

    client = app.test_client()
    client.get("/login")
    with client.session_transaction() as session:
        csrf = session["csrf_token"]
    assert client.post("/login", data={
        "username": account, "password": password, "csrf_token": csrf,
    }).status_code == 302
    with client.session_transaction() as session:
        csrf = session["csrf_token"]

    response = client.post("/api/scan/domain", json={
        "target": "demo-corp.test", "mode": "demo",
    }, headers={"X-CSRF-Token": csrf})
    assert response.status_code == 202, response.get_data(as_text=True)[:500]
    job_info = response.get_json()["job"]
    assert job_info["status"] == "queued"
    assert "demo-corp.test" not in str(job_info)

    status_url = job_info["status_url"]
    assert client.get(status_url).status_code == 200
    assert app.test_client().get(status_url).status_code == 401

    # SimpleWorker handles the job in this CI process, with the same env as a worker.
    connection = Redis.from_url(redis_url)
    queue = Queue("reconlens-scans", connection=connection)
    SimpleWorker([queue], connection=connection).work(burst=True)

    status_response = client.get(status_url)
    assert status_response.status_code == 200
    result = status_response.get_json()["job"]
    assert result["status"] == "finished", result
    scan_id = result["scan_id"]
    scan = client.get(result["result_url"]).get_json()["scan"]
    assert scan["id"] == scan_id
    assert scan["target"] == "demo-corp.test"
    assert scan["findings"]
    with app.app_context():
        row = get_db().execute("SELECT COUNT(*) FROM scans WHERE job_id = ?",
                               (job_info["id"],)).fetchone()
        assert row[0] == 1

    # Another authenticated analyst must not access someone else's scan or RQ job.
    other = app.test_client()
    other_user = "rq_other_" + uuid.uuid4().hex[:10]
    with app.app_context():
        db = get_db()
        db.execute("INSERT INTO users(username,password_hash,role,created_at) VALUES(?,?,?,?)",
                   (other_user, generate_password_hash(password), "analyst",
                    datetime.now(timezone.utc).isoformat()))
        db.commit()
    other.get("/login")
    with other.session_transaction() as session:
        other_csrf = session["csrf_token"]
    assert other.post("/login", data={
        "username": other_user, "password": password, "csrf_token": other_csrf,
    }).status_code == 302
    assert other.get(status_url).status_code == 404
    assert other.get(result["result_url"]).status_code == 404
