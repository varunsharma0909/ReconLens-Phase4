"""Safe local setup should work after a clean GitHub ZIP extraction."""
from __future__ import annotations

import re
from prepare_local_env import prepare_local_env


def _pairs(path):
    return dict(line.split("=", 1) for line in path.read_text().splitlines()
                if "=" in line and not line.startswith("#"))


def test_local_setup_creates_stable_secret_and_safe_defaults(tmp_path):
    path = prepare_local_env(tmp_path)
    values = _pairs(path)
    assert re.fullmatch(r"[a-f0-9]{64}", values["SECRET_KEY"])
    assert values["SESSION_COOKIE_SECURE"] == "false"
    assert values["ALLOW_LIVE_MODE"] == "false"
    assert values["ASYNC_SCANS_ENABLED"] == "false"
    original = path.read_bytes()
    assert prepare_local_env(tmp_path).read_bytes() == original


def test_local_setup_repairs_blank_secret_without_overwriting_others(tmp_path):
    path = tmp_path / ".env"
    path.write_text("SECRET_KEY=\nSESSION_COOKIE_SECURE=true\nREDIS_URL=redis://test.invalid/1\n")
    prepare_local_env(tmp_path)
    values = _pairs(path)
    assert re.fullmatch(r"[a-f0-9]{64}", values["SECRET_KEY"])
    assert values["SESSION_COOKIE_SECURE"] == "true"  # Do not weaken TLS settings.
    assert values["REDIS_URL"] == "redis://test.invalid/1"


def test_local_setup_keeps_provided_key_and_never_rotates(tmp_path):
    path = tmp_path / ".env"
    path.write_text("SECRET_KEY=existing-stable-private-key\nSESSION_COOKIE_SECURE=false\n")
    prepare_local_env(tmp_path)
    assert _pairs(path)["SECRET_KEY"] == "existing-stable-private-key"
