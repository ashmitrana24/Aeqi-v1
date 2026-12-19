"""Beta invite codes: create (admin), check and consume (signup)."""

from __future__ import annotations

import secrets
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import ColumnElement, or_, select, update
from sqlalchemy.orm import Session

from clauseguard.db.models import InviteCode


def _usable(now: datetime) -> tuple[ColumnElement[bool], ...]:
    return (
        InviteCode.used_count < InviteCode.max_uses,
        or_(InviteCode.expires_at.is_(None), InviteCode.expires_at > now),
    )


def find_usable_invite(db: Session, code: str | None) -> InviteCode | None:
    """The invite if it exists, has uses left and has not expired. Does not consume."""
    if not code or not code.strip():
        return None
    now = datetime.now(UTC)
    return db.execute(
        select(InviteCode).where(InviteCode.code == code.strip(), *_usable(now))
    ).scalar_one_or_none()


def consume_invite(db: Session, invite_id: uuid.UUID) -> bool:
    """Use one slot. A single conditional UPDATE, so two signups racing for the
    last use cannot both succeed. False if the invite ran out in between."""
    now = datetime.now(UTC)
    row = db.execute(
        update(InviteCode)
        .where(InviteCode.id == invite_id, *_usable(now))
        .values(used_count=InviteCode.used_count + 1)
        .returning(InviteCode.id)
    ).first()
    return row is not None


def create_invite(
    db: Session, created_by: uuid.UUID, max_uses: int, expires_in_days: int | None
) -> InviteCode:
    invite = InviteCode(
        id=uuid.uuid4(),
        code=secrets.token_urlsafe(9),  # 12 URL-safe chars, ~72 bits
        max_uses=max_uses,
        used_count=0,
        expires_at=datetime.now(UTC) + timedelta(days=expires_in_days) if expires_in_days else None,
        created_by=created_by,
    )
    db.add(invite)
    db.commit()
    db.refresh(invite)
    return invite
