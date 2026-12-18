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


# --- CSRF coverage ----------------------------------------------------------


def _state_changing_routes() -> list[tuple[str, str]]:
    from fastapi.routing import APIRoute

    def walk(items: list, prefix: str = "") -> list[tuple[str, str]]:
        found = []
        for route in items:
            if isinstance(route, APIRoute):
                for method in route.methods & {"POST", "PUT", "PATCH", "DELETE"}:
                    # Placeholder ids are fine: CSRF middleware runs before routing.
                    found.append((method, (prefix + route.path).replace("{", "").replace("}", "")))
            elif hasattr(route, "original_router"):  # FastAPI's lazily included router
                ctx = getattr(route, "include_context", None)
                found += walk(route.original_router.routes, prefix + (getattr(ctx, "prefix", "") or ""))
        return found

    return sorted(set(walk(create_app().routes)))


@pytest.mark.integration
def test_every_state_changing_route_rejects_missing_or_foreign_origin(test_cfg: Settings) -> None:
    from clauseguard.auth.csrf import CSRF_EXEMPT_PATHS

    token = _new_session(_user("origin_sweep@example.com"))
    routes = _state_changing_routes()
    assert len(routes) >= 15, routes  # guard against the sweep silently finding nothing

    for headers in ({}, {"Origin": "https://evil.example"}):
        client = TestClient(create_app(), base_url=ORIGIN)
        csrf = generate_csrf_token()
        client.cookies.set("cg_session", token)
        client.cookies.set("cg_csrf", csrf)
        for method, path in routes:
            res = client.request(method, path, headers={**headers, "X-CSRF-Token": csrf}, json={})
            assert res.status_code == 403, f"{method} {path} with {headers or 'no Origin'} -> {res.status_code}"
            assert res.json()["error"] == "csrf_failed"

    # Double-submit token: every non-exempt route also needs the header.
    client = TestClient(create_app(), base_url=ORIGIN)
    client.cookies.set("cg_session", token)
    client.cookies.set("cg_csrf", generate_csrf_token())
    for method, path in routes:
        if path.rstrip("/") in CSRF_EXEMPT_PATHS:
            continue
        res = client.request(method, path, headers={"Origin": ORIGIN}, json={})
        assert res.status_code == 403, f"{method} {path} without X-CSRF-Token -> {res.status_code}"


# --- Email tokens -----------------------------------------------------------


def _email_token(user_id: uuid.UUID, purpose: str) -> str:
    from datetime import timedelta

    from clauseguard.auth.security import generate_secure_token
    from clauseguard.db.models import EmailToken

    raw, token_hash = generate_secure_token()
    with get_session() as s:
        s.add(
            EmailToken(
                id=uuid.uuid4(), user_id=user_id, purpose=purpose, token_hash=token_hash,
                expires_at=datetime.now(UTC) + timedelta(hours=1),
            )
        )
        s.commit()
    return raw


@pytest.mark.integration
def test_reset_token_cannot_verify_email_and_verify_token_cannot_reset(test_cfg: Settings) -> None:
    user_id = _user("purpose@example.com", verified=False)
    reset_token = _email_token(user_id, "reset")
    verify_token = _email_token(user_id, "verify")
    client = _client()

    assert client.post("/v1/auth/verify-email", json={"token": reset_token}).status_code == 400
    res = client.post("/v1/auth/reset-password", json={"token": verify_token, "new_password": "AnotherStrongPass2027!"})
    assert res.status_code == 400
    with get_session() as s:
        user = s.get(User, user_id)
        assert user.email_verified_at is None
        from clauseguard.auth.passwords import verify_password

        assert verify_password(PASSWORD, user.password_hash), "password must be unchanged"


@pytest.mark.integration
def test_resend_verification_invalidates_the_previous_link(test_cfg: Settings) -> None:
    user_id = _user("resend_old@example.com", verified=False)
    old_token = _email_token(user_id, "verify")

    res = _client().post("/v1/auth/resend-verification", json={"email": "resend_old@example.com"})
    assert res.status_code == 200
    assert _client().post("/v1/auth/verify-email", json={"token": old_token}).status_code == 400


# --- Error and log leaks ----------------------------------------------------


@pytest.mark.integration
def test_validation_errors_never_echo_submitted_values(test_cfg: Settings) -> None:
    secret = "SuperSecretPw-XYZ-123"
    client = _client()
    for body in (
        {"email": 12345, "password": {"nested": secret}},
        {"email": ["x"], "password": [secret]},
    ):
        res = client.post("/v1/auth/login", json=body)
        assert res.status_code == 422
        assert secret not in res.text
        data = res.json()
        assert data["error"] == "validation_error"
        assert isinstance(data["detail"], str) and "password" in data["detail"]


@pytest.mark.unit
def test_password_verification_errors_log_type_not_message(caplog: pytest.LogCaptureFixture) -> None:
    from clauseguard.auth.passwords import verify_password

    stored_hash = "$argon2id$v=19$m=65536,t=3,p=4$not-a-real-hash-with-secret-material"
    assert verify_password("whatever", stored_hash) is False
    assert "not-a-real-hash" not in caplog.text


# --- Admin role -------------------------------------------------------------


@pytest.fixture
def admin_cfg(test_cfg: Settings, monkeypatch: pytest.MonkeyPatch) -> Settings:
    from clauseguard.config import get_settings, reset_settings

    monkeypatch.setenv("ADMIN_EMAILS", " Boss@Example.com , second@example.com ")
    reset_settings()
    yield get_settings()
    reset_settings()


@pytest.mark.integration
def test_admin_route_is_hidden_from_everyone_but_listed_verified_admins(admin_cfg: Settings) -> None:
    admin = _client(_new_session(_user("boss@example.com")))
    member = _client(_new_session(_user("member@example.com")))
    unverified_admin = _client(_new_session(_user("second@example.com", verified=False)))

    assert admin.get("/v1/admin/whoami").status_code == 200
    assert admin.get("/v1/admin/whoami").json() == {"admin": True}
    assert member.get("/v1/admin/whoami").status_code == 404  # route not revealed
    assert unverified_admin.get("/v1/admin/whoami").status_code in (403, 404)
    assert _client().get("/v1/admin/whoami").status_code == 401


@pytest.mark.integration
def test_me_reports_admin_flag(admin_cfg: Settings) -> None:
    assert _client(_new_session(_user("boss@example.com"))).get("/v1/auth/me").json()["is_admin"] is True
    assert _client(_new_session(_user("member@example.com"))).get("/v1/auth/me").json()["is_admin"] is False


@pytest.mark.integration
def test_no_admins_by_default(test_cfg: Settings) -> None:
    assert test_cfg.admin_email_set == frozenset()
    assert _client(_new_session(_user("boss@example.com"))).get("/v1/admin/whoami").status_code == 404
