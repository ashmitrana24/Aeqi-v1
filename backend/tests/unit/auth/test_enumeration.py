"""Account-existence must not leak through signup, resend-verification or password reset.

Each endpoint must do the same work and return the same body whether or not the
email belongs to an account, and must never wait on SMTP inside the request:
mail goes out as a background task after the response.
"""

from __future__ import annotations

import types
from unittest.mock import MagicMock

import pytest
from fastapi import BackgroundTasks

from clauseguard.api import auth_routes
from clauseguard.auth.schemas import (
    RequestPasswordResetRequest,
    ResendVerificationRequest,
    SignupRequest,
)
from clauseguard.config import Settings

PASSWORD = "CorrectHorseBatteryStaple1!"


class _NoLimit:
    def check_signup(self, ip: str) -> None:
        return None

    def check_resend_verification(self, email: str, ip: str) -> None:
        return None

    def check_password_reset(self, email: str, ip: str) -> None:
        return None


class _RecordingMailer:
    def __init__(self) -> None:
        self.sent: list[str] = []

    def send_verification_email(self, to: str, token: str) -> None:
        self.sent.append(f"verify:{to}")

    def send_password_reset_email(self, to: str, token: str) -> None:
        self.sent.append(f"reset:{to}")


class _FailingMailer:
    def send_verification_email(self, to: str, token: str) -> None:
        raise ConnectionRefusedError("smtp down")

    def send_password_reset_email(self, to: str, token: str) -> None:
        raise ConnectionRefusedError("smtp down")


def _request() -> MagicMock:
    req = MagicMock()
    req.headers = {}
    req.cookies = {}
    req.client = types.SimpleNamespace(host="127.0.0.1")
    return req


def _db(existing: object | None) -> MagicMock:
    db = MagicMock()
    db.execute.return_value.scalar_one_or_none.return_value = existing
    return db


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch) -> dict:
    mailer = _RecordingMailer()
    hashes: list[str] = []
    monkeypatch.setattr(auth_routes, "RateLimiter", lambda: _NoLimit())
    monkeypatch.setattr(auth_routes, "get_mailer", lambda _cfg: mailer)
    monkeypatch.setattr(auth_routes, "hash_password", lambda pw: hashes.append(pw) or "hashed")
    return {"mailer": mailer, "hashes": hashes, "cfg": Settings(mail_backend="console", require_email_verification=True)}


def _existing_user(verified: bool = False) -> types.SimpleNamespace:
    return types.SimpleNamespace(
        id="00000000-0000-0000-0000-000000000001",
        email="taken@example.com",
        email_verified_at="2026-01-01" if verified else None,
        deleted_at=None,
    )


@pytest.mark.unit
def test_signup_same_work_and_body_for_new_and_existing_email(env: dict) -> None:
    bodies, hash_counts = [], []
    for existing in (None, _existing_user()):
        env["hashes"].clear()
        tasks = BackgroundTasks()
        res = auth_routes.signup(SignupRequest(email="taken@example.com", password=PASSWORD), _request(), _db(existing), env["cfg"], tasks)
        bodies.append(res.body)
        hash_counts.append(len(env["hashes"]))
    assert bodies[0] == bodies[1]
    assert hash_counts == [1, 1], "existing-email path must pay the same Argon2 cost"


@pytest.mark.unit
@pytest.mark.parametrize("endpoint", ["signup", "resend", "reset"])
def test_mail_is_sent_after_the_response_not_inside_it(env: dict, endpoint: str) -> None:
    tasks = BackgroundTasks()
    cfg = env["cfg"]
    if endpoint == "signup":
        auth_routes.signup(SignupRequest(email="new@example.com", password=PASSWORD), _request(), _db(None), cfg, tasks)
    elif endpoint == "resend":
        auth_routes.resend_verification(_request(), _db(_existing_user()), cfg, tasks, ResendVerificationRequest(email="taken@example.com"))
    else:
        auth_routes.request_password_reset(RequestPasswordResetRequest(email="taken@example.com"), _request(), _db(_existing_user(verified=True)), cfg, tasks)
    assert env["mailer"].sent == [], "mail must not be sent inside the request"
    assert len(tasks.tasks) == 1


@pytest.mark.unit
@pytest.mark.parametrize("endpoint", ["resend", "reset"])
def test_known_and_unknown_email_get_identical_responses(env: dict, endpoint: str) -> None:
    bodies = []
    for existing in (None, _existing_user(verified=endpoint == "reset")):
        tasks = BackgroundTasks()
        if endpoint == "resend":
            res = auth_routes.resend_verification(_request(), _db(existing), env["cfg"], tasks, ResendVerificationRequest(email="taken@example.com"))
        else:
            res = auth_routes.request_password_reset(RequestPasswordResetRequest(email="taken@example.com"), _request(), _db(existing), env["cfg"], tasks)
        bodies.append((res.status_code, res.body))
    assert bodies[0] == bodies[1]


@pytest.mark.unit
def test_smtp_failure_is_logged_not_revealed(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture) -> None:
    monkeypatch.setattr(auth_routes, "RateLimiter", lambda: _NoLimit())
    monkeypatch.setattr(auth_routes, "get_mailer", lambda _cfg: _FailingMailer())
    cfg = Settings(mail_backend="console", require_email_verification=True)
    tasks = BackgroundTasks()
    res = auth_routes.request_password_reset(
        RequestPasswordResetRequest(email="taken@example.com"), _request(), _db(_existing_user(verified=True)), cfg, tasks
    )
    assert res.status_code == 200
    assert b"couldn't send" not in res.body
    for task in tasks.tasks:
        task.func(*task.args, **task.kwargs)  # must swallow and log, never raise
    assert "ConnectionRefusedError" in caplog.text
    assert "taken@example.com" not in caplog.text
