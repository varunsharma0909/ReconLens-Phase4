"""Phase 4 targeted security, retry-policy and release packaging tests."""
from __future__ import annotations

from pathlib import Path
from zipfile import ZipFile

from test_team_security import csrf, login, private_app


def test_https_security_headers_and_no_store(tmp_path):
    app = private_app(tmp_path)
    app.config["SESSION_COOKIE_SECURE"] = True
    client = app.test_client()
    response = client.get("/login", environ_overrides={"wsgi.url_scheme": "https"})
    assert response.status_code == 200
    assert "max-age=" in response.headers["Strict-Transport-Security"]
    assert "script-src 'self'" in response.headers["Content-Security-Policy"]
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    cookie = response.headers.get("Set-Cookie", "")
    assert "Secure" in cookie
    assert "HttpOnly" in cookie
    assert "SameSite=Lax" in cookie
    assert client.get("/api/scans").headers["Cache-Control"] == "no-store"


def test_sensitive_endpoints_have_csrf_and_authentication(tmp_path):
    app = private_app(tmp_path)
    client = app.test_client()
    assert client.get("/api/admin/audit").status_code == 401
    assert client.get("/api/scans.csv").status_code == 401
    assert login(client, "alice").status_code == 302
    assert client.post("/logout").status_code == 403
    response = client.post("/api/scan/domain", json={"mode": "demo", "target": "demo-corp.test"})
    assert response.status_code == 403
    assert client.get("/api/admin/audit").status_code == 403
    assert client.post("/logout", headers=csrf(client)).status_code == 302
    assert client.get("/api/me").status_code == 401


def test_reconlens_queue_retries_and_timeouts(monkeypatch):
    from flask import Flask
    from jobs import enqueue_scan

    observed = {}

    class QueueSpy:
        def enqueue(self, *args, **kwargs):
            observed["args"] = args
            observed["kwargs"] = kwargs

            class Job:
                id = "fake-safe-job-id"
            return Job()

    monkeypatch.setattr("jobs.queue_client", lambda: QueueSpy())
    app = Flask(__name__)
    app.config.update(SCAN_JOB_TIMEOUT=180, SCAN_JOB_TTL=3600)
    with app.app_context():
        result = enqueue_scan("domain", "demo-corp.test", "demo", None, 7)
    assert result.id == "fake-safe-job-id"
    assert observed["args"][0] == "jobs.run_scan_job"
    assert observed["kwargs"]["meta"]["owner_id"] == 7
    assert observed["kwargs"]["job_timeout"] == 180
    assert observed["kwargs"]["result_ttl"] == 3600
    assert observed["kwargs"]["failure_ttl"] == 3600
    retry = observed["kwargs"]["retry"]
    assert retry.max == 2
    assert list(retry.intervals) == [30, 120]
    assert "demo-corp.test" not in observed["kwargs"]["description"]


def test_clean_export_excludes_sensitive_files(tmp_path):
    from scripts.export_clean_zip import build_archive

    (tmp_path / "app.py").write_text("# app", encoding="utf-8")
    (tmp_path / ".env.example").write_text("SECRET_KEY=", encoding="utf-8")
    (tmp_path / "START_RECONLENS_WINDOWS.bat").write_text("@echo off", encoding="utf-8")
    (tmp_path / ".env").write_text("SECRET_KEY=EXAMPLE-SECRET-DO-NOT-PACKAGE", encoding="utf-8")
    (tmp_path / "notes_passwords.txt").write_text("PRIVATE-NOTES", encoding="utf-8")
    (tmp_path / "database").mkdir()
    (tmp_path / "database" / "osint.db").write_bytes(b"PRIVATE-DATABASE")
    (tmp_path / "database" / "osint.db-wal").write_bytes(b"PRIVATE-WAL")
    (tmp_path / "database" / "schema.sql").write_text("select 1;", encoding="utf-8")
    (tmp_path / "services").mkdir()
    (tmp_path / "services" / "collector.py").write_text("# safe", encoding="utf-8")
    (tmp_path / "services" / "certificate.pem").write_text("PRIVATE-KEY", encoding="utf-8")
    output = build_archive(tmp_path, tmp_path / "audit-test.zip")
    with ZipFile(output) as bundle:
        assert bundle.testzip() is None
        names = bundle.namelist()
        assert "ReconLens/services/collector.py" in names
        assert "ReconLens/database/schema.sql" in names
        assert "ReconLens/.env.example" in names
        assert "ReconLens/.env" not in names
        assert all("passwords" not in name for name in names)
        assert not any(name.endswith((".db", ".db-wal", ".pem", ".zip")) for name in names)
        assert b"EXAMPLE-SECRET" not in b"".join(bundle.read(name) for name in names)
