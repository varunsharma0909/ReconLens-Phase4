"""Phase 3 security checks that do not require PostgreSQL or Redis to run."""
from test_team_security import csrf, login, private_app


def test_unconfigured_async_mode_fails_closed(tmp_path):
    app = private_app(tmp_path)
    app.config["ASYNC_SCANS_ENABLED"] = True
    client = app.test_client()
    assert login(client, "alice").status_code == 302
    response = client.post(
        "/api/scan/domain",
        json={"target": "demo-corp.test", "mode": "demo"},
        headers=csrf(client),
    )
    assert response.status_code == 503
    assert response.get_json()["error"]["code"] == "queue_not_configured"
    # The unauthenticated public request must not create a job.
    assert app.test_client().post(
        "/api/scan/domain", json={"target": "demo-corp.test"},
    ).status_code == 401


def test_no_job_details_are_leaked_while_async_is_disabled(tmp_path):
    app = private_app(tmp_path)
    client = app.test_client()
    assert login(client, "alice").status_code == 302
    result = client.get("/api/jobs/an-arbitrary-id")
    assert result.status_code == 404
    assert result.get_json()["error"]["code"] == "not_found"


def test_async_mode_preserves_scan_validation(tmp_path):
    app = private_app(tmp_path)
    app.config["ASYNC_SCANS_ENABLED"] = True
    client = app.test_client()
    assert login(client, "alice").status_code == 302
    missing = client.post("/api/scan/domain", json={"target": "example.com", "mode": "live"},
                          headers=csrf(client))
    assert missing.status_code == 403
    assert missing.get_json()["error"]["code"] in ("live_disabled", "authorization_required")
    invalid = client.post("/api/scan/domain", json={"target": "", "mode": "demo"},
                          headers=csrf(client))
    assert invalid.status_code == 400
    assert invalid.get_json()["error"]["code"] == "invalid_input"
