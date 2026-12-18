"""Integration tests for authentication endpoints, session cookies, and account lifecycle."""

from __future__ import annotations

import re
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from clauseguard.api.main import create_app
from clauseguard.config import Settings
from clauseguard.storage.file_store import FileStore


@pytest.fixture
def auth_client(test_cfg: Settings, file_store: FileStore) -> TestClient:
    app = create_app()
    return TestClient(app, base_url="http://localhost:3000")


@pytest.mark.integration
def test_full_auth_flow_and_lifecycle(auth_client: TestClient, tmp_path: Path) -> None:
    client = auth_client
    origin_header = {"Origin": "http://localhost:3000"}

    # 1. Fetch CSRF token
    csrf_res = client.get("/v1/auth/csrf")
    assert csrf_res.status_code == 200
    csrf_token = csrf_res.json()["csrf_token"]
    assert csrf_token
    assert "cg_csrf" in client.cookies

    csrf_headers = {
        "Origin": "http://localhost:3000",
        "X-CSRF-Token": csrf_token,
    }

    # 2. Signup
    unique_id = uuid.uuid4().hex[:8]
    email = f"testflow_{unique_id}@example.com"
    pwd = "my-secure-password-12345"
    signup_res = client.post(
        "/v1/auth/signup",
        json={"email": email, "password": pwd, "full_name": "Test Flow User"},
        headers=origin_header,
    )
    assert signup_res.status_code == 200
    assert "If that email can be used, we sent a message" in signup_res.json()["message"]

    # Read the verification token from mail storage
    from clauseguard.config import get_settings
    mail_dir = Path(get_settings().mail_storage_dir)
    user_mails = list(mail_dir.glob(f"*{unique_id}*.txt"))
    assert len(user_mails) >= 1
    latest_mail = sorted(user_mails, key=lambda f: f.stat().st_mtime)[-1]
    mail_content = latest_mail.read_text(encoding="utf-8")
    assert email in mail_content

    # Extract token
    match = re.search(r"token=([a-zA-Z0-9_\-]+)", mail_content)
    assert match is not None
    verify_token = match.group(1)

    # 3. Verify Email
    verify_res = client.post(
        "/v1/auth/verify-email",
        json={"token": verify_token},
        headers=csrf_headers,
    )
    assert verify_res.status_code == 200
    assert "Email verified successfully" in verify_res.json()["message"]

    # 4. Login
    login_res = client.post(
        "/v1/auth/login",
        json={"email": email, "password": pwd, "remember_me": True},
        headers=origin_header,
    )
    assert login_res.status_code == 200
    user_data = login_res.json()
    assert user_data["email"] == email
    assert user_data["email_verified"] is True
    assert "cg_session" in client.cookies

    # Refresh CSRF token for subsequent state changes
    csrf_token = client.cookies["cg_csrf"]
    csrf_headers["X-CSRF-Token"] = csrf_token

    # 5. GET /v1/auth/me
    me_res = client.get("/v1/auth/me")
    assert me_res.status_code == 200
    assert me_res.json()["email"] == email

    # 6. Change Password
    new_pwd = "brand-new-secure-password-67890"
    change_res = client.post(
        "/v1/auth/change-password",
        json={"current_password": pwd, "new_password": new_pwd},
        headers=csrf_headers,
    )
    assert change_res.status_code == 200
    assert "Password changed successfully" in change_res.json()["message"]

    # 7. Old password no longer works
    fail_login = client.post(
        "/v1/auth/login",
        json={"email": email, "password": pwd},
        headers=origin_header,
    )
    assert fail_login.status_code == 401

    # New password works
    succ_login = client.post(
        "/v1/auth/login",
        json={"email": email, "password": new_pwd},
        headers=origin_header,
    )
    assert succ_login.status_code == 200

    csrf_token = client.cookies["cg_csrf"]
    csrf_headers["X-CSRF-Token"] = csrf_token

    # 8. Password Reset Request & Reset Flow
    reset_req_res = client.post(
        "/v1/auth/request-password-reset",
        json={"email": email},
        headers=origin_header,
    )
    assert reset_req_res.status_code == 200

    latest_mail = sorted(mail_dir.glob("*.txt"), key=lambda f: f.stat().st_mtime)[-1]
    mail_content = latest_mail.read_text(encoding="utf-8")
    assert "Reset your password" in mail_content
    match = re.search(r"token=([a-zA-Z0-9_\-]+)", mail_content)
    assert match is not None
    reset_token = match.group(1)

    final_pwd = "final-fresh-password-abcdef123"
    reset_res = client.post(
        "/v1/auth/reset-password",
        json={"token": reset_token, "new_password": final_pwd},
        headers=csrf_headers,
    )
    assert reset_res.status_code == 200

    # Sessions are revoked after reset -> /v1/auth/me returns 401
    me_after_reset = client.get("/v1/auth/me")
    assert me_after_reset.status_code == 401

    # Login with reset password
    login_after_reset = client.post(
        "/v1/auth/login",
        json={"email": email, "password": final_pwd},
        headers=origin_header,
    )
    assert login_after_reset.status_code == 200

    csrf_token = client.cookies["cg_csrf"]
    csrf_headers["X-CSRF-Token"] = csrf_token

    # 9. Delete Account
    del_res = client.request(
        "DELETE",
        "/v1/auth/account",
        json={"password": final_pwd},
        headers=csrf_headers,
    )
    assert del_res.status_code == 204

    # Account no longer exists
    me_after_del = client.get("/v1/auth/me")
    assert me_after_del.status_code == 401


@pytest.mark.integration
def test_resend_verification_endpoint(auth_client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    client = auth_client
    from clauseguard.config import get_settings, reset_settings
    # X-Forwarded-For below simulates a second client behind one trusted proxy.
    monkeypatch.setenv("TRUSTED_PROXY_COUNT", "1")
    reset_settings()
    mail_dir = Path(get_settings().mail_storage_dir)
    origin_header = {"Origin": "http://localhost:3000"}

    # 1. Signup unverified user
    uid = uuid.uuid4().hex[:8]
    email = f"resend_test_user_{uid}@example.com"
    signup_res = client.post(
        "/v1/auth/signup",
        json={"email": email, "password": "secure-password-12345", "full_name": "Resend Tester"},
        headers=origin_header,
    )
    assert signup_res.status_code == 200

    # Record mails count for this user
    initial_mails = list(mail_dir.glob(f"*{uid}*"))

    # 2. Unauthenticated resend with valid unverified email
    # Clear cookies so client has NO session cookie and NO CSRF cookie
    client.cookies.clear()
    res = client.post(
        "/v1/auth/resend-verification",
        json={"email": email},
        headers=origin_header,
    )
    assert res.status_code == 200
    assert res.json()["message"] == "Verification email sent if eligible."

    # Verify new mail file was created for this user
    after_mails = list(mail_dir.glob(f"*{uid}*"))
    assert len(after_mails) == len(initial_mails) + 1
    newest_mail = sorted(after_mails, key=lambda f: f.stat().st_mtime)[-1]
    assert email in newest_mail.read_text(encoding="utf-8")

    # 3. Unknown email gets the exact same response and does NOT write a mail file
    unknown_email = f"nonexistent_{uid}@example.com"
    res_unknown = client.post(
        "/v1/auth/resend-verification",
        json={"email": unknown_email},
        headers=origin_header,
    )
    assert res_unknown.status_code == 200
    assert res_unknown.json()["message"] == "Verification email sent if eligible."
    assert len(list(mail_dir.glob(f"*{unknown_email}*"))) == 0

    # 4. Rate limit: 5 requests per hour per email and per IP
    # We already made 2 requests from this client/IP (1 for email, 1 for unknown_email).
    # Next 3 requests should succeed (reaching 5 total for this IP).
    for _ in range(3):
        r = client.post(
            "/v1/auth/resend-verification",
            json={"email": email},
            headers=origin_header,
        )
        assert r.status_code == 200

    # 6th request from this IP must be rate limited with 429
    r_limited = client.post(
        "/v1/auth/resend-verification",
        json={"email": email},
        headers=origin_header,
    )
    assert r_limited.status_code == 429
    assert "Retry-After" in r_limited.headers

    # 5. Authenticated resend works without JSON body
    email2 = f"resend_auth_{uid}@example.com"
    pwd2 = "secure-password-12345"
    client.post(
        "/v1/auth/signup",
        json={"email": email2, "password": pwd2, "full_name": "Auth Resender"},
        headers={"Origin": "http://localhost:3000", "X-Forwarded-For": "10.0.0.2"},
    )
    login_res = client.post(
        "/v1/auth/login",
        json={"email": email2, "password": pwd2},
        headers={"Origin": "http://localhost:3000", "X-Forwarded-For": "10.0.0.2"},
    )
    assert login_res.status_code == 200
    assert "cg_session" in client.cookies
    csrf_token = client.cookies["cg_csrf"]

    auth_res = client.post(
        "/v1/auth/resend-verification",
        headers={
            "Origin": "http://localhost:3000",
            "X-CSRF-Token": csrf_token,
            "X-Forwarded-For": "10.0.0.2",
        },
    )
    assert auth_res.status_code == 200
    assert auth_res.json()["message"] == "Verification email sent if eligible."

