"""Integration tests for authentication endpoints, session cookies, and account lifecycle."""

from __future__ import annotations

import re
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
    email = "testflow@example.com"
    pwd = "my-secure-password-12345"
    signup_res = client.post(
        "/v1/auth/signup",
        json={"email": email, "password": pwd, "full_name": "Test Flow User"},
        headers=origin_header,
    )
    assert signup_res.status_code == 200
    assert "If that email can be used, we sent a message" in signup_res.json()["message"]

    # Read the verification token from mail storage
    mail_dir = Path("./storage/mails")
    mail_files = list(mail_dir.glob("*.txt"))
    assert len(mail_files) >= 1
    # Find latest mail for testflow
    latest_mail = sorted(mail_files, key=lambda f: f.stat().st_mtime)[-1]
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
