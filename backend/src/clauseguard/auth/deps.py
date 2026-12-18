"""FastAPI auth dependencies: get_current_user and get_verified_user."""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session as DBSession

from clauseguard.api.deps import get_cfg, get_db
from clauseguard.auth.sessions import get_session_and_user_by_token
from clauseguard.config import Settings
from clauseguard.db.models import User

logger = logging.getLogger("clauseguard.auth.deps")


class AuthError(Exception):
    """Custom exception for structured authentication and authorization errors."""

    def __init__(
        self,
        status_code: int,
        error: str,
        detail: str,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.status_code = status_code
        self.error = error
        self.detail = detail
        self.headers = headers or {}
        super().__init__(detail)


def get_current_user(
    request: Request,
    db: Annotated[DBSession, Depends(get_db)],
    cfg: Annotated[Settings, Depends(get_cfg)],
) -> User:
    """Dependency: retrieve currently authenticated user from session cookie.

    Raises AuthError(401) if cookie missing, invalid, or expired.
    """
    token = request.cookies.get(cfg.cookie_name)
    if not token:
        raise AuthError(
            status_code=401,
            error="unauthorized",
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Cookie"},
        )

    res = get_session_and_user_by_token(db, token)
    if res is None:
        raise AuthError(
            status_code=401,
            error="unauthorized",
            detail="Session invalid or expired.",
            headers={"WWW-Authenticate": "Cookie"},
        )

    _sess, user = res
    return user


def get_verified_user(
    current_user: Annotated[User, Depends(get_current_user)],
    cfg: Annotated[Settings, Depends(get_cfg)],
) -> User:
    """Dependency: require authenticated user with verified email.

    Raises AuthError(403) with code 'email_not_verified' if unverified.
    """
    if cfg.require_email_verification and current_user.email_verified_at is None:
        raise AuthError(
            status_code=403,
            error="email_not_verified",
            detail="Please verify your email address to perform this action.",
        )
    return current_user


def is_admin(user: User, cfg: Settings) -> bool:
    """True when the user's email is listed in ADMIN_EMAILS and the email is verified."""
    return user.email_verified_at is not None and user.email.strip().lower() in cfg.admin_email_set


def require_admin(
    current_user: Annotated[User, Depends(get_verified_user)],
    cfg: Annotated[Settings, Depends(get_cfg)],
) -> User:
    """Dependency for admin-only routes.

    Non-admins get 404, not 403, so the route's existence is not revealed.
    Every granted admin request is logged by user id (never by email).
    """
    if not is_admin(current_user, cfg):
        raise AuthError(status_code=404, error="not_found", detail="Not found.")
    logger.info("Admin access granted to user %s", current_user.id)
    return current_user
