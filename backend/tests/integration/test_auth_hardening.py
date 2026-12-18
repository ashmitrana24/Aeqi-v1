"""Phase 4 auth hardening: session hygiene, CSRF coverage, email tokens, admin role."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from clauseguard.api.main import create_app
from clauseguard.auth.csrf import generate_csrf_token
from clauseguard.auth.passwords import hash_password
from clauseguard.auth.sessions import create_session, get_session_and_user_by_token
from clauseguard.config import Settings
from clauseguard.db.models import User
from clauseguard.db.session import get_session

ORIGIN = "http://localhost:3000"
PASSWORD = "ComplexSecretPass2026!"


def _user(email: str, verified: bool = True) -> uuid.UUID:
    with get_session() as s:
        user = User(
            id=uuid.uuid4(),
            email=email,
            password_hash=hash_password(PASSWORD),
            email_verified_at=datetime.now(UTC) if verified else None,
        )
        s.add(user)
        s.commit()
        return user.id


def _new_session(user_id: uuid.UUID) -> str:
    with get_session() as s:
        user = s.get(User, user_id)
        _sess, token = create_session(s, user)
        return token


def _session_valid(token: str) -> bool:
    with get_session() as s:
        return get_session_and_user_by_token(s, token) is not None


def _client(session_token: str | None = None) -> TestClient:
    client = TestClient(create_app(), base_url=ORIGIN)
    csrf = generate_csrf_token()
    client.cookies.set("cg_csrf", csrf)
    if session_token:
        client.cookies.set("cg_session", session_token)
    client.headers.update({"Origin": ORIGIN, "X-CSRF-Token": csrf})
    return client


# --- Session hygiene -------------------------------------------------------


@pytest.mark.integration
def test_login_revokes_the_session_cookie_it_replaces(test_cfg: Settings) -> None:
    """A session token presented at login must not stay alive next to the new one."""
    user_id = _user("rotate@example.com")
    old_token = _new_session(user_id)
    client = _client(old_token)

    res = client.post("/v1/auth/login", json={"email": "rotate@example.com", "password": PASSWORD})
    assert res.status_code == 200
    new_token = res.cookies.get("cg_session")
    assert new_token and new_token != old_token
    assert not _session_valid(old_token)
    assert _session_valid(new_token)


@pytest.mark.integration
def test_sign_out_other_sessions_keeps_only_the_current_one(test_cfg: Settings) -> None:
    user_id = _user("others@example.com")
    current = _new_session(user_id)
    phone = _new_session(user_id)
    laptop = _new_session(user_id)
    other_user_session = _new_session(_user("bystander@example.com"))

    res = _client(current).post("/v1/auth/sessions/revoke-others")
    assert res.status_code == 200
    assert res.json()["revoked"] == 2
    assert _session_valid(current)
    assert not _session_valid(phone)
    assert not _session_valid(laptop)
    assert _session_valid(other_user_session)


@pytest.mark.integration
def test_sign_out_other_sessions_requires_login_and_csrf(test_cfg: Settings) -> None:
    assert _client().post("/v1/auth/sessions/revoke-others").status_code == 401
    token = _new_session(_user("nocsrf@example.com"))
    bare = TestClient(create_app(), base_url=ORIGIN)
    bare.cookies.set("cg_session", token)
    assert bare.post("/v1/auth/sessions/revoke-others", headers={"Origin": ORIGIN}).status_code == 403


@pytest.mark.integration
def test_account_deletion_clears_session_and_csrf_cookies(test_cfg: Settings) -> None:
    token = _new_session(_user("bye@example.com"))
    res = _client(token).request("DELETE", "/v1/auth/account", json={"password": PASSWORD})
    assert res.status_code == 204
    set_cookie = " ".join(res.headers.get_list("set-cookie"))
    assert "cg_session=" in set_cookie and "cg_csrf=" in set_cookie
    assert not _session_valid(token)
