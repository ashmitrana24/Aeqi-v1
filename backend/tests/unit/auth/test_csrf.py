"""Unit tests for CSRF protection and Origin validation."""

from __future__ import annotations

import pytest
from starlette.requests import Request

from clauseguard.auth.csrf import generate_csrf_token, validate_csrf, validate_origin
from clauseguard.config import Settings


def make_request(
    method: str = "POST",
    path: str = "/v1/documents",
    headers: dict[str, str] | None = None,
    cookies: dict[str, str] | None = None,
) -> Request:
    hdrs = list((headers or {}).items())
    scope = {
        "type": "http",
        "method": method,
        "path": path,
        "headers": [(k.lower().encode("latin1"), v.encode("latin1")) for k, v in hdrs],
    }
    req = Request(scope)
    if cookies:
        req._cookies = cookies
    return req


@pytest.mark.unit
def test_origin_validation() -> None:
    cfg = Settings(cors_allowed_origins=["http://localhost:3000", "https://app.clauseguard.com"])

    # Valid origin
    req1 = make_request(headers={"Origin": "http://localhost:3000"})
    assert validate_origin(req1, cfg)

    # Valid referer fallback
    req2 = make_request(headers={"Referer": "https://app.clauseguard.com/dashboard"})
    assert validate_origin(req2, cfg)

    # Disallowed origin
    req3 = make_request(headers={"Origin": "https://evil-attacker.com"})
    assert not validate_origin(req3, cfg)

    # Missing origin and referer
    req4 = make_request()
    assert not validate_origin(req4, cfg)


@pytest.mark.unit
def test_csrf_exempt_paths() -> None:
    cfg = Settings(cors_allowed_origins=["http://localhost:3000"])

    # /v1/auth/login is exempt from X-CSRF-Token header, but still requires valid Origin
    req = make_request(
        method="POST",
        path="/v1/auth/login",
        headers={"Origin": "http://localhost:3000"},
    )
    assert validate_csrf(req, cfg) is None

    # Invalid Origin on exempt path fails
    req_bad_origin = make_request(
        method="POST",
        path="/v1/auth/login",
        headers={"Origin": "https://evil.com"},
    )
    err = validate_csrf(req_bad_origin, cfg)
    assert err is not None
    assert err.status_code == 403


@pytest.mark.unit
def test_csrf_double_submit_success() -> None:
    cfg = Settings(cors_allowed_origins=["http://localhost:3000"])
    token = generate_csrf_token()

    req = make_request(
        method="POST",
        path="/v1/documents",
        headers={
            "Origin": "http://localhost:3000",
            "X-CSRF-Token": token,
        },
        cookies={"cg_csrf": token},
    )
    assert validate_csrf(req, cfg) is None


@pytest.mark.unit
def test_csrf_double_submit_mismatch_or_missing() -> None:
    cfg = Settings(cors_allowed_origins=["http://localhost:3000"])
    token = generate_csrf_token()

    # Missing header
    req_missing_hdr = make_request(
        method="POST",
        path="/v1/documents",
        headers={"Origin": "http://localhost:3000"},
        cookies={"cg_csrf": token},
    )
    err = validate_csrf(req_missing_hdr, cfg)
    assert err is not None
    assert err.status_code == 403

    # Missing cookie
    req_missing_cookie = make_request(
        method="POST",
        path="/v1/documents",
        headers={"Origin": "http://localhost:3000", "X-CSRF-Token": token},
    )
    err = validate_csrf(req_missing_cookie, cfg)
    assert err is not None
    assert err.status_code == 403

    # Token mismatch
    req_mismatch = make_request(
        method="POST",
        path="/v1/documents",
        headers={"Origin": "http://localhost:3000", "X-CSRF-Token": "wrong-token"},
        cookies={"cg_csrf": token},
    )
    err = validate_csrf(req_mismatch, cfg)
    assert err is not None
    assert err.status_code == 403


@pytest.mark.unit
def test_safe_methods_bypass_csrf() -> None:
    cfg = Settings(cors_allowed_origins=["http://localhost:3000"])
    req_get = make_request(method="GET", path="/v1/documents")
    assert validate_csrf(req_get, cfg) is None
