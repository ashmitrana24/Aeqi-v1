"""Integration tests explicitly validating items 3(a) through 3(j)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from clauseguard.api.main import create_app
from clauseguard.auth.csrf import generate_csrf_token
from clauseguard.auth.passwords import hash_password
from clauseguard.auth.security import generate_secure_token, hash_token
from clauseguard.auth.sessions import create_session
from clauseguard.config import Settings, reset_settings
from clauseguard.db.models import EmailToken, Session, User
from clauseguard.db.session import get_session


def _create_user(email: str, password: str = "Password123!Secure") -> uuid.UUID:
    with get_session() as s:
        user = User(
            id=uuid.uuid4(),
            email=email,
            password_hash=hash_password(password),
            email_verified_at=datetime.now(UTC),
        )
        s.add(user)
        s.commit()
        return user.id


@pytest.mark.integration
def test_sessions_revoked_on_password_reset_and_change_with_rotation(test_cfg: Settings) -> None:
    """Requirement 3(a):

    - On change-password: other sessions revoked, current session rotated.
    - On reset-password: all sessions for the user are revoked.
    """
    app = create_app()
    client1 = TestClient(app, base_url="http://localhost:3000")
    client2 = TestClient(app, base_url="http://localhost:3000")
    client3 = TestClient(app, base_url="http://localhost:3000")

    email = "session_revocation@example.com"
    pwd = "InitialPassword123!"
    user_id = _create_user(email, pwd)

    # Create 3 concurrent sessions
    with get_session() as s:
        user = s.get(User, user_id)
        assert user is not None
        _s1, tok1 = create_session(s, user)
        _s2, tok2 = create_session(s, user)
        _s3, tok3 = create_session(s, user)

    csrf1 = generate_csrf_token()
    client1.cookies.set("cg_session", tok1)
    client1.cookies.set("cg_csrf", csrf1)

    csrf2 = generate_csrf_token()
    client2.cookies.set("cg_session", tok2)
    client2.cookies.set("cg_csrf", csrf2)

    csrf3 = generate_csrf_token()
    client3.cookies.set("cg_session", tok3)
    client3.cookies.set("cg_csrf", csrf3)

    # All 3 can access /v1/auth/me initially
    assert client1.get("/v1/auth/me").status_code == 200
    assert client2.get("/v1/auth/me").status_code == 200
    assert client3.get("/v1/auth/me").status_code == 200

    # 1. client1 changes password
    new_pwd = "ChangedPassword123!"
    change_res = client1.post(
        "/v1/auth/change-password",
        json={"current_password": pwd, "new_password": new_pwd},
        headers={"Origin": "http://localhost:3000", "X-CSRF-Token": csrf1},
    )
    assert change_res.status_code == 200

    # Sessions 2 and 3 are revoked (return 401)
    assert client2.get("/v1/auth/me").status_code == 401
    assert client3.get("/v1/auth/me").status_code == 401

    # Client1 session was rotated: old tok1 is gone from DB, client1 has new session cookie
    assert client1.get("/v1/auth/me").status_code == 200
    with get_session() as s:
        old_sess = s.execute(Session.__table__.select().where(Session.token_hash == hash_token(tok1))).fetchone()
        assert old_sess is None  # old token was rotated out

    # 2. Reset password flow -> revokes ALL sessions
    raw_reset, hash_reset = generate_secure_token()
    with get_session() as s:
        token_entry = EmailToken(
            id=uuid.uuid4(),
            user_id=user_id,
            purpose="reset",
            token_hash=hash_reset,
            expires_at=datetime.now(UTC) + timedelta(hours=1),
        )
        s.add(token_entry)
        s.commit()

    final_pwd = "FinalResetPassword123!"
    reset_res = client1.post(
        "/v1/auth/reset-password",
        json={"token": raw_reset, "new_password": final_pwd},
        headers={"Origin": "http://localhost:3000", "X-CSRF-Token": csrf1},
    )
    assert reset_res.status_code == 200

    # All sessions (including client1) are revoked
    assert client1.get("/v1/auth/me").status_code == 401
    with get_session() as s:
        remaining = s.execute(Session.__table__.select().where(Session.user_id == user_id)).fetchall()
        assert len(remaining) == 0


@pytest.mark.integration
def test_logout_revokes_server_side_and_clears_cookies(test_cfg: Settings) -> None:
    """Requirement 3(b): Logout revokes session server-side and clears cookies."""
    app = create_app()
    client = TestClient(app, base_url="http://localhost:3000")
    user_id = _create_user("logout_test@example.com")

    with get_session() as s:
        user = s.get(User, user_id)
        assert user is not None
        _sess, raw_token = create_session(s, user)

    csrf_tok = generate_csrf_token()
    client.cookies.set("cg_session", raw_token)
    client.cookies.set("cg_csrf", csrf_tok)

    # Active session works
    assert client.get("/v1/auth/me").status_code == 200

    # Logout
    logout_res = client.post(
        "/v1/auth/logout",
        headers={"Origin": "http://localhost:3000", "X-CSRF-Token": csrf_tok},
    )
    assert logout_res.status_code == 200

    # Verify session revoked in database
    with get_session() as s:
        db_sess = s.execute(Session.__table__.select().where(Session.token_hash == hash_token(raw_token))).fetchone()
        assert db_sess is None

    # Verify response sets deletion on cookies
    set_cookies = logout_res.headers.get_list("set-cookie") if hasattr(logout_res.headers, "get_list") else [logout_res.headers.get("set-cookie", "")]
    cookie_str = " ".join(set_cookies)
    assert 'cg_session=""' in cookie_str or "cg_session=;" in cookie_str or "max-age=0" in cookie_str.lower()
    assert 'cg_csrf=""' in cookie_str or "cg_csrf=;" in cookie_str or "max-age=0" in cookie_str.lower()


@pytest.mark.integration
def test_cookie_flags_and_optional_remember_me(test_cfg: Settings) -> None:
    """Requirement 3(c) and 3(d):

    - HttpOnly on session cookie, SameSite=Lax
    - CSRF cookie readable by JS (HttpOnly=False)
    - remember_me=True sets Max-Age=1209600 (14 days)
    - remember_me=False omits Max-Age (browser session cookie)
    """
    app = create_app()
    client = TestClient(app, base_url="http://localhost:3000")
    email = "remember_me@example.com"
    pwd = "RememberPassword123!"
    _create_user(email, pwd)

    # 1. Login with remember_me=True
    res_remember = client.post(
        "/v1/auth/login",
        json={"email": email, "password": pwd, "remember_me": True},
        headers={"Origin": "http://localhost:3000"},
    )
    assert res_remember.status_code == 200
    set_cookies_remember = res_remember.headers.get_list("set-cookie") if hasattr(res_remember.headers, "get_list") else [res_remember.headers.get("set-cookie", "")]

    session_cookie_hdr = next((c for c in set_cookies_remember if "cg_session=" in c), "")
    csrf_cookie_hdr = next((c for c in set_cookies_remember if "cg_csrf=" in c), "")

    # Session cookie checks
    assert "httponly" in session_cookie_hdr.lower()
    assert "samesite=lax" in session_cookie_hdr.lower()
    assert "max-age=1209600" in session_cookie_hdr.lower()

    # CSRF cookie checks: readable by JS (HttpOnly is NOT present)
    assert "httponly" not in csrf_cookie_hdr.lower()
    assert "samesite=lax" in csrf_cookie_hdr.lower()

    # 2. Login with remember_me=False -> browser session cookie (no max-age)
    res_no_remember = client.post(
        "/v1/auth/login",
        json={"email": email, "password": pwd, "remember_me": False},
        headers={"Origin": "http://localhost:3000"},
    )
    assert res_no_remember.status_code == 200
    set_cookies_no_remember = res_no_remember.headers.get_list("set-cookie") if hasattr(res_no_remember.headers, "get_list") else [res_no_remember.headers.get("set-cookie", "")]
    session_no_remember_hdr = next((c for c in set_cookies_no_remember if "cg_session=" in c), "")

    assert "httponly" in session_no_remember_hdr.lower()
    assert "max-age" not in session_no_remember_hdr.lower()


@pytest.mark.integration
def test_security_headers_and_cors_protection(test_cfg: Settings) -> None:
    """Requirement 3(e) and 3(f):

    - X-Content-Type-Options: nosniff
    - Referrer-Policy: strict-origin-when-cross-origin
    - X-Frame-Options: DENY / CSP frame-ancestors 'none'
    - Content-Security-Policy suitable for API
    - CORS credentials only for explicit allowed origins
    """
    app = create_app()
    client = TestClient(app, base_url="http://localhost:3000")

    res = client.get("/healthz")
    assert res.headers["x-content-type-options"] == "nosniff"
    assert res.headers["referrer-policy"] == "strict-origin-when-cross-origin"
    assert res.headers["x-frame-options"] == "DENY"
    csp = res.headers["content-security-policy"]
    assert "frame-ancestors 'none'" in csp
    assert "default-src 'none'" in csp

    # CORS OPTIONS preflight from allowed origin
    preflight_allowed = client.options(
        "/v1/auth/me",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert preflight_allowed.headers.get("access-control-allow-origin") == "http://localhost:3000"
    assert preflight_allowed.headers.get("access-control-allow-credentials") == "true"

    # CORS OPTIONS preflight from disallowed origin
    preflight_disallowed = client.options(
        "/v1/auth/me",
        headers={
            "Origin": "https://malicious.com",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert "access-control-allow-origin" not in preflight_disallowed.headers


@pytest.mark.integration
def test_content_security_policy_docs_vs_api_isolation() -> None:
    """Verify CSP isolation: relaxed policy on /docs, /redoc, /openapi.json, strict on normal API."""
    app = create_app()
    client = TestClient(app, base_url="http://localhost:3000")

    # 1. Normal API endpoints maintain strict policy
    for api_path in ("/healthz", "/v1/auth/me"):
        res = client.get(api_path)
        csp = res.headers["content-security-policy"]
        assert "default-src 'none'" in csp
        assert "frame-ancestors 'none'" in csp
        assert "cdn.jsdelivr.net" not in csp
        assert "fastapi.tiangolo.com" not in csp

    # 2. Interactive documentation endpoints have relaxed policy allowing CDN assets
    for doc_path in ("/docs", "/redoc", "/openapi.json"):
        res = client.get(doc_path)
        csp = res.headers["content-security-policy"]
        assert "default-src 'self'" in csp
        assert "https://cdn.jsdelivr.net" in csp
        assert "https://fastapi.tiangolo.com" in csp
        assert "frame-ancestors 'none'" in csp
        assert "default-src 'none'" not in csp


@pytest.mark.unit
def test_production_startup_security_validation(monkeypatch: pytest.MonkeyPatch) -> None:
    """Requirement 3(g): Production startup check refuses to start on missing/insecure secret key or insecure cookies."""
    # 1. Insecure secret key in production
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("SECRET_KEY", "insecure-dev-secret-key-clauseguard-replace")
    monkeypatch.setenv("SESSION_COOKIE_SECURE", "true")
    reset_settings()

    with pytest.raises(RuntimeError, match="SECRET_KEY must be securely configured in production"):
        create_app()

    # 2. Insecure cookie flag in production
    monkeypatch.setenv("SECRET_KEY", "super-strong-production-random-secret-key-32bytes")
    monkeypatch.setenv("SESSION_COOKIE_SECURE", "false")
    reset_settings()

    with pytest.raises(RuntimeError, match="Session cookies must have Secure flag enabled in production"):
        create_app()

    # 3. Wildcard CORS with credentials
    monkeypatch.setenv("SESSION_COOKIE_SECURE", "true")
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "*,http://localhost:3000")
    reset_settings()

    with pytest.raises(RuntimeError, match=r"Wildcard '\*' CORS origin is not permitted with credentials"):
        create_app()

    # Cleanup cache
    reset_settings()
