"""Beta feedback: any verified user can send a short note from the app."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session as DBSession

from clauseguard.api.deps import get_db
from clauseguard.auth.deps import get_verified_user
from clauseguard.auth.rate_limit import RateLimiter, rate_limit_response
from clauseguard.auth.schemas import FeedbackCreateRequest
from clauseguard.db.models import BetaFeedback, User
from clauseguard.schemas.api import ErrorResponse

feedback_router = APIRouter(tags=["Feedback"])

_PER_HOUR = 20


@feedback_router.post("/v1/feedback", status_code=201)
def send_feedback(
    req: FeedbackCreateRequest,
    user: Annotated[User, Depends(get_verified_user)],
    db: Annotated[DBSession, Depends(get_db)],
) -> JSONResponse:
    message = req.message.strip()
    if not message:
        return JSONResponse(
            status_code=400,
            content=ErrorResponse(error="empty_feedback", detail="Please write a message first.").model_dump(),
        )
    retry_after = RateLimiter().check_fixed_window(f"cg:rl:feedback:{user.id}", _PER_HOUR, 3600)
    if retry_after is not None:
        return rate_limit_response(retry_after)

    db.add(BetaFeedback(user_id=user.id, message=message, page=(req.page or "").strip() or None))
    db.commit()
    return JSONResponse(status_code=201, content={"message": "Thanks, your feedback was sent."})
