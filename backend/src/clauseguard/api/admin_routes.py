"""Admin-only routes. Every route here depends on ``require_admin``."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession

from clauseguard.api.deps import get_db
from clauseguard.auth.deps import require_admin
from clauseguard.auth.invites import create_invite
from clauseguard.auth.schemas import InviteCreateRequest, InviteOut
from clauseguard.db.models import InviteCode, User

admin_router = APIRouter(prefix="/v1/admin", tags=["Admin"])

Admin = Annotated[User, Depends(require_admin)]
DB = Annotated[DBSession, Depends(get_db)]


@admin_router.get("/whoami", include_in_schema=False)
def admin_whoami(_admin: Admin) -> dict[str, bool]:
    """Lets an operator check that ADMIN_EMAILS is configured for their account."""
    return {"admin": True}


@admin_router.post("/invites", response_model=InviteOut, status_code=201)
def admin_create_invite(req: InviteCreateRequest, admin: Admin, db: DB) -> InviteCode:
    return create_invite(db, admin.id, req.max_uses, req.expires_in_days)


@admin_router.get("/invites", response_model=list[InviteOut])
def admin_list_invites(_admin: Admin, db: DB) -> list[InviteCode]:
    return list(db.execute(select(InviteCode).order_by(InviteCode.created_at.desc()).limit(200)).scalars())
