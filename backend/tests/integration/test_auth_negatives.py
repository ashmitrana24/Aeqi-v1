"""Integration tests for all required authentication and security negative cases."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pymupdf
import pytest
from fastapi.testclient import TestClient

from clauseguard.api.main import create_app
from clauseguard.auth.csrf import generate_csrf_token
from clauseguard.auth.passwords import hash_password
from clauseguard.auth.security import generate_secure_token, hash_token
from clauseguard.auth.sessions import create_session
from clauseguard.config import Settings
from clauseguard.db.models import Document, EmailToken, Session, User
from clauseguard.db.session import get_session
from clauseguard.storage.file_store import FileStore


def _make_pdf(text: str = "Negative Test PDF Document") -> bytes:
    doc = pymupdf.open()
    p = doc.new_page(width=595, height=842)
    p.insert_textbox(pymupdf.Rect(50, 50, 500, 700), text)
    b = doc.tobytes()
    doc.close()
    return b


def _create_user(email: str, verified: bool = True) -> tuple[uuid.UUID, str]:
    """Helper to create user and session, returns (user_id, raw_session_token)."""
    with get_session() as s:
        user = User(
            id=uuid.uuid4(),
            email=email,
            password_hash=hash_password("ComplexSecretPass2026!"),
            email_verified_at=datetime.now(UTC) if verified else None,
        )
        s.add(user)
        s.commit()
        s.refresh(user)
        user_id = user.id
        _sess, raw_session_token = create_session(s, user)
        return user_id, raw_session_token


@pytest.mark.integration
def test_missing_csrf_token_on_state_changing_request_returns_403(test_cfg: Settings) -> None:
    """Missing X-CSRF-Token on a state-changing POST/DELETE request returns 403."""
    app = create_app()
    client = TestClient(app, base_url="http://localhost:3000")
    _user_id, session_token = _create_user("csrf_missing@example.com")

    client.cookies.set("cg_session", session_token)
    # Set the CSRF cookie, but OMIT the X-CSRF-Token header
    client.cookies.set("cg_csrf", generate_csrf_token())

    # State-changing request with valid Origin but missing header
    res = client.post(
        "/v1/auth/resend-verification",
        headers={"Origin": "http://localhost:3000"},
    )
    assert res.status_code == 403
    data = res.json()
    assert data["error"] == "csrf_failed"
    assert "Missing CSRF token header" in data["detail"]


@pytest.mark.integration
def test_wrong_origin_on_state_changing_request_returns_403(test_cfg: Settings) -> None:
    """Wrong Origin returns 403."""
    app = create_app()
    client = TestClient(app, base_url="http://localhost:3000")
    _user_id, session_token = _create_user("origin_wrong@example.com")

    csrf_tok = generate_csrf_token()
    client.cookies.set("cg_session", session_token)
    client.cookies.set("cg_csrf", csrf_tok)

    # Disallowed external origin
    res = client.post(
        "/v1/auth/resend-verification",
        headers={
            "Origin": "https://evil-hacker-site.com",
            "X-CSRF-Token": csrf_tok,
        },
    )
    assert res.status_code == 403
    data = res.json()
    assert data["error"] == "csrf_failed"
    assert "Invalid or missing request Origin" in data["detail"]


@pytest.mark.integration
def test_user_a_session_with_user_b_document_returns_404_on_file_and_json(
    test_cfg: Settings,
    file_store: FileStore,
) -> None:
    """A session cookie from user A used with a document id of user B returns 404 for /file as well as JSON routes."""
    app = create_app()
    client_a = TestClient(app, base_url="http://localhost:3000")

    _user_a_id, session_token_a = _create_user("user_a_neg@example.com")
    user_b_id, _session_token_b = _create_user("user_b_neg@example.com")

    # Upload document for user B
    pdf_bytes = _make_pdf("Confidential User B Document")
    import hashlib
    sha256 = hashlib.sha256(pdf_bytes).hexdigest()
    storage_key = file_store.save(pdf_bytes, sha256)

    doc_b_id = uuid.uuid4()
    with get_session() as s:
        doc_b = Document(
            id=doc_b_id,
            user_id=user_b_id,
            sha256=sha256,
            original_filename="user_b.pdf",
            size_bytes=len(pdf_bytes),
            storage_key=storage_key,
        )
        s.add(doc_b)
        s.commit()

    # User A connects
    csrf_a = generate_csrf_token()
    client_a.cookies.set("cg_session", session_token_a)
    client_a.cookies.set("cg_csrf", csrf_a)
    headers_a = {
        "Origin": "http://localhost:3000",
        "X-CSRF-Token": csrf_a,
    }

    # 1. JSON endpoint
    res_json = client_a.get(f"/v1/documents/{doc_b_id}", headers=headers_a)
    assert res_json.status_code == 404
    assert res_json.json()["error"] == "not_found"

    # 2. PDF stream endpoint (/file)
    res_file = client_a.get(f"/v1/documents/{doc_b_id}/file", headers=headers_a)
    assert res_file.status_code == 404
    assert res_file.json()["error"] == "not_found"


@pytest.mark.integration
def test_deleted_account_session_no_longer_works(test_cfg: Settings) -> None:
    """A deleted account's session no longer works and returns 401."""
    app = create_app()
    client = TestClient(app, base_url="http://localhost:3000")
    user_id, session_token = _create_user("deleted_user@example.com")

    client.cookies.set("cg_session", session_token)
    # Valid initially
    assert client.get("/v1/auth/me").status_code == 200

    # Soft-delete the user account
    with get_session() as s:
        u = s.get(User, user_id)
        assert u is not None
        u.deleted_at = datetime.now(UTC)
        s.commit()

    # Session access is now rejected with 401
    res = client.get("/v1/auth/me")
    assert res.status_code == 401
    assert res.json()["error"] == "unauthorized"


@pytest.mark.integration
def test_expired_session_is_rejected(test_cfg: Settings) -> None:
    """An expired session is rejected and returns 401."""
    app = create_app()
    client = TestClient(app, base_url="http://localhost:3000")
    _user_id, session_token = _create_user("expired_sess@example.com")

    # Manually expire the session in the DB
    with get_session() as s:
        tok_hash = hash_token(session_token)
        sess = s.execute(_select_sess := Session.__table__.select().where(Session.token_hash == tok_hash)).fetchone()
        assert sess is not None
        s.execute(
            Session.__table__.update()
            .where(Session.token_hash == tok_hash)
            .values(expires_at=datetime.now(UTC) - timedelta(hours=1))
        )
        s.commit()

    client.cookies.set("cg_session", session_token)
    res = client.get("/v1/auth/me")
    assert res.status_code == 401
    assert res.json()["error"] == "unauthorized"


@pytest.mark.integration
def test_used_or_expired_email_token_is_rejected(test_cfg: Settings) -> None:
    """Used or expired email tokens are rejected with 400 token_invalid_or_expired."""
    app = create_app()
    client = TestClient(app, base_url="http://localhost:3000")
    user_id, _session_token = _create_user("token_neg@example.com", verified=False)

    csrf_tok = generate_csrf_token()
    client.cookies.set("cg_csrf", csrf_tok)
    headers = {
        "Origin": "http://localhost:3000",
        "X-CSRF-Token": csrf_tok,
    }

    # 1. Create an already expired token
    raw_exp, hash_exp = generate_secure_token()
    with get_session() as s:
        t_exp = EmailToken(
            id=uuid.uuid4(),
            user_id=user_id,
            purpose="verify",
            token_hash=hash_exp,
            expires_at=datetime.now(UTC) - timedelta(hours=2),
        )
        s.add(t_exp)
        s.commit()

    res_exp = client.post(
        "/v1/auth/verify-email",
        json={"token": raw_exp},
        headers=headers,
    )
    assert res_exp.status_code == 400
    assert res_exp.json()["error"] == "token_invalid_or_expired"

    # 2. Create a used token
    raw_used, hash_used = generate_secure_token()
    with get_session() as s:
        t_used = EmailToken(
            id=uuid.uuid4(),
            user_id=user_id,
            purpose="verify",
            token_hash=hash_used,
            expires_at=datetime.now(UTC) + timedelta(hours=24),
            used_at=datetime.now(UTC) - timedelta(minutes=10),
        )
        s.add(t_used)
        s.commit()

    res_used = client.post(
        "/v1/auth/verify-email",
        json={"token": raw_used},
        headers=headers,
    )
    assert res_used.status_code == 400
    assert res_used.json()["error"] == "token_invalid_or_expired"
