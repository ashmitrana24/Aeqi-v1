"""Beta invite codes: admin-created, required at signup when enabled, single-use slots."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from clauseguard.api.main import create_app
from clauseguard.auth.csrf import generate_csrf_token
from clauseguard.auth.passwords import hash_password
from clauseguard.auth.sessions import create_session
from clauseguard.config import Settings
from clauseguard.db.models import InviteCode, User
from clauseguard.db.session import get_session

ORIGIN = "http://localhost:3000"
PASSWORD = "Correct-Horse-Battery-9"


@pytest.fixture
def beta_cfg(test_cfg: Settings, monkeypatch: pytest.MonkeyPatch) -> Settings:
    from clauseguard.config import get_settings, reset_settings

    monkeypatch.setenv("BETA_INVITE_REQUIRED", "true")
    monkeypatch.setenv("ADMIN_EMAILS", "boss@example.com")
    reset_settings()
    yield get_settings()
    reset_settings()


def _client(email: str | None = None) -> TestClient:
    client = TestClient(create_app(), base_url=ORIGIN)
    csrf = generate_csrf_token()
    client.cookies.set("cg_csrf", csrf)
    client.headers.update({"Origin": ORIGIN, "X-CSRF-Token": csrf})
    if email:
        with get_session() as s:
            user = s.execute(select(User).where(User.email == email)).scalar_one_or_none()
            if user is None:
                user = User(id=uuid.uuid4(), email=email, password_hash=hash_password(PASSWORD),
                            email_verified_at=datetime.now(UTC))
                s.add(user)
                s.commit()
            _sess, token = create_session(s, user)
        client.cookies.set("cg_session", token)
    return client


def _signup(client: TestClient, email: str, code: str | None) -> dict:
    resp = client.post("/v1/auth/signup", json={"email": email, "password": PASSWORD, "invite_code": code})
    return {"status": resp.status_code, **resp.json()}


def _invite(max_uses: int = 1) -> str:
    resp = _client("boss@example.com").post("/v1/admin/invites", json={"max_uses": max_uses})
    assert resp.status_code == 201, resp.text
    return resp.json()["code"]


@pytest.mark.integration
def test_signup_needs_a_valid_code_and_consumes_one_use(beta_cfg: Settings) -> None:
    code = _invite(max_uses=1)
    anon = _client()

    assert _signup(anon, "a@example.com", None)["error"] == "invalid_invite"
    assert _signup(anon, "a@example.com", "nope")["error"] == "invalid_invite"
    assert _signup(anon, "a@example.com", code)["status"] == 200
    assert _signup(anon, "b@example.com", code)["error"] == "invalid_invite"  # used up

    with get_session() as s:
        invite = s.execute(select(InviteCode).where(InviteCode.code == code)).scalar_one()
        user = s.execute(select(User).where(User.email == "a@example.com")).scalar_one()
        assert invite.used_count == 1
        assert user.invite_code_id == invite.id


@pytest.mark.integration
def test_bad_code_answer_does_not_reveal_registered_emails(beta_cfg: Settings) -> None:
    _client("taken@example.com")
    anon = _client()
    taken = _signup(anon, "taken@example.com", "nope")
    fresh = _signup(anon, "fresh@example.com", "nope")
    assert taken == fresh


@pytest.mark.integration
def test_existing_email_does_not_burn_an_invite(beta_cfg: Settings) -> None:
    _client("taken@example.com")
    code = _invite(max_uses=1)
    assert _signup(_client(), "taken@example.com", code)["status"] == 200  # generic answer
    with get_session() as s:
        assert s.execute(select(InviteCode.used_count).where(InviteCode.code == code)).scalar_one() == 0


@pytest.mark.integration
def test_expired_code_is_rejected(beta_cfg: Settings) -> None:
    code = _invite()
    with get_session() as s:
        invite = s.execute(select(InviteCode).where(InviteCode.code == code)).scalar_one()
        invite.expires_at = datetime.now(UTC) - timedelta(minutes=1)
        s.commit()
    assert _signup(_client(), "late@example.com", code)["error"] == "invalid_invite"


@pytest.mark.integration
def test_only_admins_can_create_or_list_invites(beta_cfg: Settings) -> None:
    user = _client("someone@example.com")
    assert user.post("/v1/admin/invites", json={}).status_code == 404
    assert user.get("/v1/admin/invites").status_code == 404
    code = _invite(max_uses=3)
    listed = _client("boss@example.com").get("/v1/admin/invites").json()
    assert [(i["code"], i["max_uses"], i["used_count"]) for i in listed] == [(code, 3, 0)]


@pytest.mark.integration
def test_no_code_needed_when_invites_are_off(test_cfg: Settings) -> None:
    assert _signup(_client(), "open@example.com", None)["status"] == 200
