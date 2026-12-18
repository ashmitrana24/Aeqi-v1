"""Server-side session management with sliding expiry and 30-day absolute cap."""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import Response
from sqlalchemy import delete, select
from sqlalchemy.orm import Session as DBSession

from clauseguard.auth.security import generate_secure_token, hash_token
from clauseguard.config import Settings, get_settings
from clauseguard.db.models import Session, User

logger = logging.getLogger("clauseguard.auth.sessions")

SLIDING_DURATION = timedelta(days=14)
ABSOLUTE_CAP_DURATION = timedelta(days=30)
SLIDING_REFRESH_INTERVAL = timedelta(hours=1)  # Only bump last_seen/expires if at least 1h has elapsed


def create_session(
    db: DBSession,
    user: User,
    *,
    user_agent: str | None = None,
    ip: str | None = None,
) -> tuple[Session, str]:
    """Create a new server-side session for *user*.

    Returns:
        (Session model instance, raw_token)
    """
    now = datetime.now(UTC)
    raw_token, token_hash = generate_secure_token()
    expires_at = now + SLIDING_DURATION

    sess = Session(
        id=uuid.uuid4(),
        user_id=user.id,
        token_hash=token_hash,
        created_at=now,
        expires_at=expires_at,
        last_seen_at=now,
        user_agent=user_agent[:512] if user_agent else None,
        ip=ip[:64] if ip else None,
    )
    db.add(sess)
    db.flush()
    return sess, raw_token


def get_session_and_user_by_token(
    db: DBSession,
    raw_token: str,
) -> tuple[Session, User] | None:
    """Look up session and user by raw token.

    Validates sliding expiration and 30-day absolute cap.
    Updates sliding expiration if valid.
    """
    token_hash = hash_token(raw_token)
    sess = db.execute(
        select(Session).where(Session.token_hash == token_hash)
    ).scalar_one_or_none()

    if sess is None:
        return None

    now = datetime.now(UTC)

    # Check expired (either sliding or absolute)
    absolute_expiry = sess.created_at + ABSOLUTE_CAP_DURATION
    if now >= sess.expires_at or now >= absolute_expiry:
        # Expired - remove from DB
        db.execute(delete(Session).where(Session.id == sess.id))
        db.flush()
        return None

    # Load user
    user = db.get(User, sess.user_id)
    if user is None or user.deleted_at is not None:
        db.execute(delete(Session).where(Session.id == sess.id))
        db.flush()
        return None

    # Sliding expiry update if interval exceeded
    if now - sess.last_seen_at >= SLIDING_REFRESH_INTERVAL:
        sess.last_seen_at = now
        new_expires = min(now + SLIDING_DURATION, absolute_expiry)
        sess.expires_at = new_expires
        db.flush()

    return sess, user


def rotate_session(
    db: DBSession,
    old_session: Session,
    user: User,
    *,
    user_agent: str | None = None,
    ip: str | None = None,
) -> tuple[Session, str]:
    """Rotate the session id on login or sensitive state changes.

    Deletes the old session and creates a new one.
    """
    db.execute(delete(Session).where(Session.id == old_session.id))
    ua = user_agent if user_agent is not None else old_session.user_agent
    client_ip = ip if ip is not None else old_session.ip
    return create_session(db, user, user_agent=ua, ip=client_ip)


def revoke_session_by_token(db: DBSession, raw_token: str) -> bool:
    """Revoke a single session by its raw token."""
    token_hash = hash_token(raw_token)
    res = db.execute(delete(Session).where(Session.token_hash == token_hash))
    db.flush()
    return res.rowcount > 0


def revoke_other_user_sessions(db: DBSession, user_id: uuid.UUID, keep_raw_token: str) -> int:
    """Revoke every session of a user except the one identified by ``keep_raw_token``."""
    res = db.execute(
        delete(Session).where(Session.user_id == user_id, Session.token_hash != hash_token(keep_raw_token))
    )
    db.flush()
    return res.rowcount


def revoke_all_user_sessions(db: DBSession, user_id: uuid.UUID) -> int:
    """Revoke all sessions for a user (e.g. on password reset or change)."""
    res = db.execute(delete(Session).where(Session.user_id == user_id))
    db.flush()
    return res.rowcount


def set_session_cookie(
    response: Response,
    raw_token: str,
    *,
    remember_me: bool = True,
    cfg: Settings | None = None,
) -> None:
    """Set the session cookie on HTTP response."""
    if cfg is None:
        cfg = get_settings()

    max_age = int(SLIDING_DURATION.total_seconds()) if remember_me else None

    response.set_cookie(
        key=cfg.cookie_name,
        value=raw_token,
        max_age=max_age,
        httponly=True,
        secure=cfg.cookie_secure,
        samesite="lax",
        path="/",
    )


def clear_session_cookie(
    response: Response,
    cfg: Settings | None = None,
) -> None:
    """Clear session cookie from client."""
    if cfg is None:
        cfg = get_settings()

    response.delete_cookie(
        key=cfg.cookie_name,
        path="/",
        httponly=True,
        secure=cfg.cookie_secure,
        samesite="lax",
    )
