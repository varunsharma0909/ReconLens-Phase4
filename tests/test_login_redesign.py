"""Phase-4 login redesign: UI modes remain bound to real database roles."""
from test_team_security import private_app, csrf


def _login(client, username, role):
    client.get("/login")
    return client.post("/login", data={
        "csrf_token": csrf(client)["X-CSRF-Token"],
        "username": username,
        "password": "passphrase-12345",
        "login_role": role,
    })


def test_login_screen_has_two_access_modes_and_dashboard_brand(tmp_path):
    app = private_app(tmp_path)
    page = app.test_client().get("/login")
    assert page.status_code == 200
    assert b"RECONLENS" in page.data
    assert b"User login" in page.data
    assert b"Admin login" in page.data
    assert b'name="login_role" value="analyst"' in page.data
    assert b'name="login_role" value="admin"' in page.data
    assert b'name="csrf_token"' in page.data
    assert b'id="toggle-password"' in page.data
    assert b"js/login.js" in page.data


def test_analyst_can_only_select_user_access(tmp_path):
    app = private_app(tmp_path)
    analyst_as_admin = app.test_client()
    rejected = _login(analyst_as_admin, "alice", "admin")
    assert rejected.status_code == 401
    assert b"Invalid credentials or access type" in rejected.data
    assert b'id="login-admin" checked' in rejected.data
    assert analyst_as_admin.get("/api/me").status_code == 401

    analyst = app.test_client()
    assert _login(analyst, "alice", "analyst").status_code == 302
    assert analyst.get("/api/me").get_json()["user"]["role"] == "analyst"
    assert analyst.get("/api/admin/audit").status_code == 403


def test_admin_can_only_select_admin_access(tmp_path):
    app = private_app(tmp_path)
    admin_as_user = app.test_client()
    assert _login(admin_as_user, "admin", "analyst").status_code == 401
    assert admin_as_user.get("/api/me").status_code == 401

    admin = app.test_client()
    assert _login(admin, "admin", "admin").status_code == 302
    assert admin.get("/api/me").get_json()["user"]["role"] == "admin"
    assert admin.get("/api/admin/audit").status_code == 200


def test_invalid_access_type_does_not_authenticate(tmp_path):
    app = private_app(tmp_path)
    client = app.test_client()
    assert _login(client, "alice", "superadmin").status_code == 401
    assert client.get("/api/me").status_code == 401


def test_login_still_requires_csrf(tmp_path):
    app = private_app(tmp_path)
    client = app.test_client()
    assert client.post("/login", data={
        "username": "alice", "password": "passphrase-12345", "login_role": "analyst"
    }).status_code == 403
