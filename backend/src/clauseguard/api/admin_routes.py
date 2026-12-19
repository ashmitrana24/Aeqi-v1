"""Admin-only routes. Every route here depends on ``require_admin``."""

from __future__ import annotations

import csv
import io
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession

from clauseguard.api.deps import get_db
from clauseguard.auth.deps import require_admin
from clauseguard.auth.invites import create_invite
from clauseguard.auth.schemas import FeedbackOut, InviteCreateRequest, InviteOut
from clauseguard.db.models import BetaFeedback, InviteCode, User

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


def _feedback_rows(db: DBSession) -> list[FeedbackOut]:
    rows = db.execute(
        select(BetaFeedback, User.email)
        .join(User, User.id == BetaFeedback.user_id)
        .order_by(BetaFeedback.created_at.desc())
        .limit(1000)
    ).all()
    return [
        FeedbackOut(id=fb.id, email=email, message=fb.message, page=fb.page, created_at=fb.created_at)
        for fb, email in rows
    ]


def _csv_cell(value: object) -> str:
    """Spreadsheets run cells starting with = + - @ as formulas; prefix them with '."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


@admin_router.get("/feedback", response_model=list[FeedbackOut])
def admin_list_feedback(_admin: Admin, db: DB) -> list[FeedbackOut]:
    return _feedback_rows(db)


@admin_router.get("/feedback.csv")
def admin_export_feedback(_admin: Admin, db: DB) -> Response:
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["created_at", "email", "page", "message"])
    for fb in _feedback_rows(db):
        writer.writerow([_csv_cell(v) for v in (fb.created_at.isoformat(), fb.email, fb.page, fb.message)])
    return Response(
        content=out.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="aeqi-feedback.csv"'},
    )
