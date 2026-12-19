"""Beta feedback: verified users send it, admins list and export it as safe CSV."""

from __future__ import annotations

import csv
import io
import uuid
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from clauseguard.api.main import create_app
from clauseguard.auth.csrf import generate_csrf_token
from clauseguard.auth.passwords import hash_password
from clauseguard.auth.sessions import create_session
from clauseguard.config import Settings
from clauseguard.db.models import BetaFeedback, User
from clauseguard.db.session import get_session

ORIGIN = "http://localhost:3000"


@pytest.fixture
def admin_cfg(test_cfg: Settings, monkeypatch: pytest.MonkeyPatch) -> Settings:
    from clauseguard.config import get_settings, reset_settings

    monkeypatch.setenv("ADMIN_EMAILS", "boss@example.com")
    reset_settings()
    yield get_settings()
    reset_settings()


def _client(email: str, verified: bool = True) -> TestClient:
    client = TestClient(create_app(), base_url=ORIGIN)
    csrf = generate_csrf_token()
    client.cookies.set("cg_csrf", csrf)
    client.headers.update({"Origin": ORIGIN, "X-CSRF-Token": csrf})
    with get_session() as s:
        user = s.execute(select(User).where(User.email == email)).scalar_one_or_none()
        if user is None:
            user = User(id=uuid.uuid4(), email=email, password_hash=hash_password("Correct-Horse-9-Battery"),
                        email_verified_at=datetime.now(UTC) if verified else None)
            s.add(user)
            s.commit()
        _sess, token = create_session(s, user)
    client.cookies.set("cg_session", token)
    return client


@pytest.mark.integration
def test_user_sends_feedback_and_admin_sees_it(admin_cfg: Settings) -> None:
    user = _client("tester@example.com")
    assert user.post("/v1/feedback", json={"message": "  Love it  ", "page": "/app"}).status_code == 201
    assert user.post("/v1/feedback", json={"message": "   "}).json()["error"] == "empty_feedback"
    assert user.post("/v1/feedback", json={"message": "x" * 2001}).status_code == 422

    listed = _client("boss@example.com").get("/v1/admin/feedback").json()
    assert [(f["email"], f["message"], f["page"]) for f in listed] == [("tester@example.com", "Love it", "/app")]


@pytest.mark.integration
def test_csv_export_neutralises_formulas(admin_cfg: Settings) -> None:
    _client("tester@example.com").post("/v1/feedback", json={"message": '=HYPERLINK("http://evil","x")'})
    resp = _client("boss@example.com").get("/v1/admin/feedback.csv")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/csv")
    rows = list(csv.reader(io.StringIO(resp.text)))
    assert rows[0] == ["created_at", "email", "page", "message"]
    assert rows[1][3] == "'=HYPERLINK(\"http://evil\",\"x\")"


@pytest.mark.integration
def test_feedback_access_rules(admin_cfg: Settings) -> None:
    assert _client("new@example.com", verified=False).post("/v1/feedback", json={"message": "hi"}).status_code == 403
    tester = _client("tester@example.com")
    assert tester.get("/v1/admin/feedback").status_code == 404
    assert tester.get("/v1/admin/feedback.csv").status_code == 404


@pytest.mark.integration
def test_feedback_is_rate_limited_per_user(admin_cfg: Settings) -> None:
    user = _client("chatty@example.com")
    codes = [user.post("/v1/feedback", json={"message": f"note {i}"}).status_code for i in range(21)]
    assert codes[:20] == [201] * 20
    assert codes[20] == 429


@pytest.mark.integration
def test_feedback_is_deleted_with_the_account(admin_cfg: Settings) -> None:
    _client("leaver@example.com").post("/v1/feedback", json={"message": "bye"})
    with get_session() as s:
        s.delete(s.execute(select(User).where(User.email == "leaver@example.com")).scalar_one())
        s.commit()
        assert s.execute(select(BetaFeedback)).first() is None
