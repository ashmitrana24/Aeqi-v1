"""Unit tests for session lifecycle, sliding expiry, and absolute cap."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock

import pytest

from clauseguard.auth.security import generate_secure_token
from clauseguard.auth.sessions import (
    ABSOLUTE_CAP_DURATION,
    SLIDING_DURATION,
    create_session,
    get_session_and_user_by_token,
    rotate_session,
)
from clauseguard.db.models import Session, User


@pytest.mark.unit
def test_create_session_defaults() -> None:
    db = MagicMock()
    user = User(
        id=uuid.uuid4(),
        email="user@example.com",
        password_hash="hash",
    )
    sess, raw_token = create_session(db, user, user_agent="Mozilla/5.0", ip="127.0.0.1")

    assert sess.user_id == user.id
    assert sess.user_agent == "Mozilla/5.0"
    assert sess.ip == "127.0.0.1"
    assert len(raw_token) >= 40
    # Initial expiry should be approx now + 14 days
    diff = sess.expires_at - sess.created_at
    assert abs(diff.total_seconds() - SLIDING_DURATION.total_seconds()) < 5
    db.add.assert_called_once_with(sess)


@pytest.mark.unit
def test_session_expired_sliding_returns_none() -> None:
    db = MagicMock()
    now = datetime.now(UTC)
    raw_token, token_hash = generate_secure_token()

    # Session that expired 1 hour ago
    sess = Session(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        token_hash=token_hash,
        created_at=now - timedelta(days=15),
        expires_at=now - timedelta(hours=1),
        last_seen_at=now - timedelta(days=1),
    )
    db.execute.return_value.scalar_one_or_none.return_value = sess

    result = get_session_and_user_by_token(db, raw_token)
    assert result is None
    # DB execute should be called to delete expired session
    assert db.execute.called


@pytest.mark.unit
def test_session_absolute_cap_exceeded_returns_none() -> None:
    db = MagicMock()
    now = datetime.now(UTC)
    raw_token, token_hash = generate_secure_token()

    # Session created 31 days ago (exceeds 30 day absolute cap) even if expires_at is in future
    sess = Session(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        token_hash=token_hash,
        created_at=now - timedelta(days=31),
        expires_at=now + timedelta(days=5),
        last_seen_at=now,
    )
    db.execute.return_value.scalar_one_or_none.return_value = sess

    result = get_session_and_user_by_token(db, raw_token)
    assert result is None


@pytest.mark.unit
def test_session_sliding_refresh_and_absolute_cap_clamping() -> None:
    db = MagicMock()
    now = datetime.now(UTC)
    raw_token, token_hash = generate_secure_token()

    # Created 25 days ago. 14 days from now would be day 39, which exceeds day 30 absolute cap.
    user_id = uuid.uuid4()
    sess = Session(
        id=uuid.uuid4(),
        user_id=user_id,
        token_hash=token_hash,
        created_at=now - timedelta(days=25),
        expires_at=now + timedelta(days=2),
        last_seen_at=now - timedelta(hours=2),  # > 1 hour ago so sliding refresh triggers
    )
    user = User(id=user_id, email="user@example.com", password_hash="hash", deleted_at=None)

    db.execute.return_value.scalar_one_or_none.return_value = sess
    db.get.return_value = user

    res = get_session_and_user_by_token(db, raw_token)
    assert res is not None
    active_sess, active_user = res
    assert active_user.id == user_id
    # Absolute cap must be enforced: expires_at cannot exceed created_at + 30 days
    max_allowed = sess.created_at + ABSOLUTE_CAP_DURATION
    assert active_sess.expires_at <= max_allowed + timedelta(seconds=2)


@pytest.mark.unit
def test_rotate_session() -> None:
    db = MagicMock()
    user = User(id=uuid.uuid4(), email="user@example.com", password_hash="hash")
    old_sess = Session(
        id=uuid.uuid4(),
        user_id=user.id,
        token_hash="old_hash",
        created_at=datetime.now(UTC),
        expires_at=datetime.now(UTC) + timedelta(days=14),
        last_seen_at=datetime.now(UTC),
        user_agent="Agent 1",
        ip="1.1.1.1",
    )

    new_sess, new_token = rotate_session(db, old_sess, user)
    assert new_sess.id != old_sess.id
    assert new_sess.token_hash != old_sess.token_hash
    assert len(new_token) >= 40
    # Old session deleted
    assert db.execute.called
