"""Public analyst self-registration is opt-in, CSRF-protected and never grants admin."""
from test_team_security import private_app, csrf
from database.db import get_db
from werkzeug.security import check_password_hash


def signup(client, username="newanalyst", password="long-secure-passphrase-2026", **extra):
    client.get("/signup")
    return client.post("/signup", data={
        "csrf_token": csrf(client)["X-CSRF-Token"],
        "username": username,
        "password": password,
        "confirm_password": password,
        **extra,
    })


def test_self_signup_disabled_by_default(tmp_path):
    app = private_app(tmp_path)
    client = app.test_client()
    assert b"Create an account" not in client.get("/login").data
    assert client.get("/signup").status_code == 404
    assert client.post("/signup", data={"username": "rogue"}).status_code == 404


def test_signup_ui_matches_login_and_only_analyst_account_created(tmp_path):
    app = private_app(tmp_path)
    app.config["ALLOW_SELF_SIGNUP"] = True
    client = app.test_client()
    login_page = client.get("/login")
    assert b"Create an account" in login_page.data
    assert b"/signup" in login_page.data
    signup_page = client.get("/signup")
    assert signup_page.status_code == 200
    assert b"RECONLENS" in signup_page.data
    assert b'confirm_password' in signup_page.data
    assert b'name="csrf_token"' in signup_page.data
    assert b"Administrator access is invitation-only" in signup_page.data
    assert b'name="login_role"' not in signup_page.data

    response = signup(client, role="admin", login_role="admin")
    assert response.status_code == 302
    assert response.headers["Location"] == "/"
    assert client.get("/api/me").get_json()["user"]["role"] == "analyst"
    assert client.get("/api/admin/audit").status_code == 403
    assert client.get("/").status_code == 200

    with app.app_context():
        row = get_db().execute(
            "SELECT id,password_hash,role FROM users WHERE username = ?", ("newanalyst",)
        ).fetchone()
        assert row["role"] == "analyst"
        assert check_password_hash(row["password_hash"], "long-secure-passphrase-2026")
        events = get_db().execute("SELECT action FROM audit_events WHERE actor_id = ?", (row["id"],)).fetchall()
        assert any(e["action"] == "self_signup" for e in events)

    assert client.post("/logout", headers=csrf(client)).status_code == 302
    client.get("/login")
    login = client.post("/login", data={
        "csrf_token": csrf(client)["X-CSRF-Token"],
        "username": "newanalyst",
        "password": "long-secure-passphrase-2026",
        "login_role": "analyst",
    })
    assert login.status_code == 302


def test_signup_csrf_and_password_validation(tmp_path):
    app = private_app(tmp_path)
    app.config["ALLOW_SELF_SIGNUP"] = True
    client = app.test_client()
    assert client.post("/signup", data={
        "username": "newanalyst",
        "password": "long-secure-passphrase-2026",
        "confirm_password": "long-secure-passphrase-2026",
    }).status_code == 403
    assert signup(client, "abc", "too-short").status_code == 400
    # Register another distinct name to keep the per-IP signup limiter below 3.
    mismatch = client.post("/signup", data={
        "csrf_token": csrf(client)["X-CSRF-Token"],
        "username": "newuser",
        "password": "long-secure-passphrase-2026",
        "confirm_password": "different-passphrase-2026",
    })
    assert mismatch.status_code == 400
    assert b"Passwords do not match" in mismatch.data
    assert client.get("/api/me").status_code == 401


def test_signup_existing_username_case_insensitive(tmp_path):
    app = private_app(tmp_path)
    app.config["ALLOW_SELF_SIGNUP"] = True
    client = app.test_client()
    duplicate = signup(client, "ALICE")
    assert duplicate.status_code == 409
    assert b"already taken" in duplicate.data
    assert client.get("/api/me").status_code == 401
