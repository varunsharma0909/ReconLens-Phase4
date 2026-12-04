"""Phase-1 small-team authentication, authorization and audit helpers.

Administrators are provisioned by a trusted CLI. Optional public sign-up
creates analyst accounts only. Production requires a stable SECRET_KEY.
"""
from __future__ import annotations

import hmac
import re
import secrets
from datetime import datetime, timezone
from functools import wraps

import click
from flask import (abort, current_app, g, jsonify, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from database.db import get_db

USERNAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{2,39}$")
UNSAFE = {"POST", "PUT", "PATCH", "DELETE"}


def current_user():
    if not hasattr(g, "security_user"):
        uid = session.get("user_id")
        g.security_user = None
        if type(uid) is int:
            row = get_db().execute(
                "SELECT id, username, role, active FROM users WHERE id = ?", (uid,)
            ).fetchone()
            if row is not None and row["active"]:
                g.security_user = dict(row)
    return g.security_user


def audit(action: str, resource: str = "", *, actor_id=None):
    if actor_id is None:
        user = current_user()
        actor_id = user["id"] if user else None
    get_db().execute(
        "INSERT INTO audit_events(actor_id, action, resource, created_at, remote_ip) "
        "VALUES(?,?,?,?,?)",
        (actor_id, action[:80], resource[:200],
         datetime.now(timezone.utc).isoformat(), request.remote_addr if request else None)
    )
    get_db().commit()


def csrf_token():
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token


def require_authentication_and_csrf():
    if current_app.config.get("AUTH_TEST_BYPASS") and current_app.testing:
        return None
    if request.endpoint == "static" or request.path == "/api/health":
        return None
    # When public signup is disabled, reject both GET and POST before
    # CSRF validation so the route is consistently unavailable (404).
    if (request.endpoint in {"security.signup", "security.signup_post"}
            and not current_app.config.get("ALLOW_SELF_SIGNUP", False)):
        abort(404)
    if request.endpoint in {"security.login", "security.login_post",
                            "security.signup", "security.signup_post"}:
        if request.method == "POST" and not valid_csrf():
            return deny(403, "csrf_failed", "Invalid or missing CSRF token.")
        return None
    user = current_user()
    if not user:
        if request.path.startswith("/api/"):
            return deny(401, "authentication_required", "Sign in to use ReconLens.")
        return redirect(url_for("security.login", next=request.path))
    if request.method in UNSAFE and not valid_csrf():
        return deny(403, "csrf_failed", "Invalid or missing CSRF token.")
    return None


def valid_csrf():
    expected = session.get("csrf_token")
    supplied = request.headers.get("X-CSRF-Token", "") or request.form.get("csrf_token", "")
    return bool(expected and supplied and hmac.compare_digest(expected, supplied))


def deny(status, code, message):
    if request.path.startswith("/api/"):
        return jsonify({"ok": False, "error": {"code": code, "message": message}}), status
    abort(status)


def can_view_scan(scan):
    if current_app.testing and current_app.config.get("AUTH_TEST_BYPASS"):
        return True
    user = current_user()
    return bool(user and (user["role"] == "admin" or scan.get("owner_id") == user["id"]))


def require_scan_access(scan):
    if not can_view_scan(scan):
        from routes.common import ApiError
        raise ApiError(404, "not_found", "Scan does not exist.")
    return scan


def admin_required(fn):
    @wraps(fn)
    def decorated(*args, **kwargs):
        if not current_user() or current_user()["role"] != "admin":
            return deny(403, "forbidden", "Administrator role required.")
        return fn(*args, **kwargs)
    return decorated


def init_security(app):
    from flask import Blueprint
    bp = Blueprint("security", __name__)

    @bp.get("/login")
    def login():
        if current_user():
            return redirect("/")
        return render_template("login.html", csrf_token=csrf_token(), error=None,
                               selected_role="analyst", username="")

    from extensions import limiter

    @bp.get("/signup")
    def signup():
        if not current_app.config.get("ALLOW_SELF_SIGNUP", False):
            abort(404)
        if current_user():
            return redirect("/")
        return render_template("login.html", signup=True, csrf_token=csrf_token(),
                               error=None, username="")

    @bp.post("/signup")
    @limiter.limit("3 per hour")
    def signup_post():
        # Public registration is deliberately opt-in. Never allow creating admins.
        if not current_app.config.get("ALLOW_SELF_SIGNUP", False):
            abort(404)
        if current_user():
            return redirect("/")

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirmation = request.form.get("confirm_password", "")

        def rejected(message, status=400):
            return render_template("login.html", signup=True, csrf_token=csrf_token(),
                                   error=message, username=username), status

        if not USERNAME.fullmatch(username):
            return rejected("Username must be 3–40 letters, numbers, dots, underscores or dashes.")
        if not 12 <= len(password) <= 128:
            return rejected("Use a password between 12 and 128 characters.")
        if not hmac.compare_digest(password, confirmation):
            return rejected("Passwords do not match.")

        db = get_db()
        if db.execute("SELECT id FROM users WHERE LOWER(username) = LOWER(?)", (username,)).fetchone():
            return rejected("That username is already taken.", 409)

        try:
            db.execute(
                "INSERT INTO users(username,password_hash,role,created_at) VALUES(?,?,?,?)",
                (username, generate_password_hash(password, method="scrypt"),
                 "analyst", datetime.now(timezone.utc).isoformat()),
            )
            db.commit()
        except Exception as exc:
            db.rollback()
            # Race-safe handling if another request registered the same name.
            if "unique" in str(exc).lower() or "duplicate key" in str(exc).lower():
                return rejected("That username is already taken.", 409)
            raise

        user = db.execute(
            "SELECT id, username, role, active FROM users WHERE LOWER(username) = LOWER(?)",
            (username,),
        ).fetchone()
        session.clear()
        session["user_id"] = user["id"]
        g.security_user = dict(user)
        csrf_token()
        audit("self_signup", "account", actor_id=user["id"])
        return redirect("/")

    @bp.post("/login")
    @limiter.limit("5 per minute")
    def login_post():
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        # UI login modes map to existing database roles. Selecting Admin is
        # never a privilege grant; the persisted account role is authoritative.
        selected_role = request.form.get("login_role", "")
        user = get_db().execute(
            "SELECT id, username, role, active, password_hash FROM users WHERE username = ?",
            (username,)
        ).fetchone()
        if (not user or not user["active"]
                or not check_password_hash(user["password_hash"], password)
                or (selected_role and selected_role != user["role"])):
            audit("login_failed", "username:" + username[:40])
            return render_template("login.html", csrf_token=csrf_token(),
                                   selected_role=selected_role if selected_role in {"analyst", "admin"} else "analyst",
                                   username=username,
                                   error="Invalid credentials or access type."), 401
        session.clear()
        session["user_id"] = user["id"]
        g.security_user = {"id": user["id"], "username": user["username"],
                           "role": user["role"], "active": user["active"]}
        csrf_token()
        audit("login", "session", actor_id=user["id"])
        return redirect("/")

    @bp.post("/logout")
    def logout():
        audit("logout", "session")
        session.clear()
        return redirect("/login")

    @bp.get("/api/me")
    def me():
        return jsonify({"ok": True, "user": current_user()})

    @bp.get("/api/admin/audit")
    @admin_required
    def audit_history():
        records = [dict(r) for r in get_db().execute(
            "SELECT e.id, u.username AS actor, e.action, e.resource, e.created_at, e.remote_ip "
            "FROM audit_events e LEFT JOIN users u ON u.id = e.actor_id "
            "ORDER BY e.id DESC LIMIT 200"
        )]
        return jsonify({"ok": True, "events": records})

    app.register_blueprint(bp)
    app.before_request(require_authentication_and_csrf)
    app.context_processor(lambda: {"csrf_token": csrf_token, "security_user": current_user()})

    @app.cli.command("create-user")
    @click.argument("username")
    @click.option("--role", type=click.Choice(["admin", "analyst"]), default="analyst")
    @click.password_option()
    def create_user(username, role, password):
        """Provision a team account from a trusted server shell."""
        if not USERNAME.fullmatch(username):
            raise click.ClickException("Username must be 3-40 alphanumeric/._- characters.")
        if len(password) < 12:
            raise click.ClickException("Password must have at least 12 characters.")
        try:
            get_db().execute(
                "INSERT INTO users(username, password_hash, role, created_at) VALUES(?,?,?,?)",
                (username, generate_password_hash(password, method="scrypt"),
                 role, datetime.now(timezone.utc).isoformat())
            )
            get_db().commit()
        except Exception as exc:
            if "UNIQUE" in str(exc):
                raise click.ClickException("Username already exists.") from exc
            raise
        click.echo(f"Created {role} account {username}." )

    @app.cli.command("check-local-admin")
    def check_local_admin():
        """Create an admin account on first run, if none exists."""
        count = get_db().execute(
            "SELECT COUNT(*) FROM users WHERE role = 'admin' AND active = 1"
        ).fetchone()[0]
        if count:
            click.echo("An active administrator already exists. Use your existing credentials.")
            return
        click.echo("First-time setup: create your local administrator.")
        username = click.prompt("Admin username", default="admin1").strip()
        if not USERNAME.fullmatch(username):
            raise click.ClickException("Username must be 3-40 alphanumeric/._- characters.")
        password = click.prompt("Password (12+ characters)", hide_input=True, confirmation_prompt=True)
        if len(password) < 12:
            raise click.ClickException("Password must have at least 12 characters.")
        try:
            get_db().execute(
                "INSERT INTO users(username,password_hash,role,created_at) VALUES(?,?,?,?)",
                (username, generate_password_hash(password, method="scrypt"),
                 "admin", datetime.now(timezone.utc).isoformat())
            )
            get_db().commit()
        except Exception as exc:
            if "UNIQUE" in str(exc):
                raise click.ClickException("Username already exists. Choose another username.") from exc
            raise
        click.echo("Administrator created. Sign in at http://127.0.0.1:5000/login")
