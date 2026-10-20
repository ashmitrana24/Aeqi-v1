"""Unit tests for the unverified user access rule."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pytest

from clauseguard.auth.deps import AuthError, get_verified_user
from clauseguard.config import Settings
from clauseguard.db.models import User


@pytest.mark.unit
def test_unverified_user_blocked_when_verification_required() -> None:
    cfg = Settings(require_email_verification=True)
    unverified_user = User(
        id=uuid.uuid4(),
        email="unverified@example.com",
        password_hash="hash",
        email_verified_at=None,
    )

    with pytest.raises(AuthError) as exc_info:
        get_verified_user(unverified_user, cfg)

    assert exc_info.value.status_code == 403
    assert exc_info.value.error == "email_not_verified"
    assert "verify your email" in exc_info.value.detail.lower()


@pytest.mark.unit
def test_unverified_user_allowed_when_verification_not_required() -> None:
    cfg = Settings(require_email_verification=False)
    unverified_user = User(
        id=uuid.uuid4(),
        email="unverified@example.com",
        password_hash="hash",
        email_verified_at=None,
    )

    result = get_verified_user(unverified_user, cfg)
    assert result.id == unverified_user.id


@pytest.mark.unit
def test_verified_user_always_allowed() -> None:
    cfg = Settings(require_email_verification=True)
    verified_user = User(
        id=uuid.uuid4(),
        email="verified@example.com",
        password_hash="hash",
        email_verified_at=datetime.now(UTC),
    )

    result = get_verified_user(verified_user, cfg)
    assert result.id == verified_user.id
