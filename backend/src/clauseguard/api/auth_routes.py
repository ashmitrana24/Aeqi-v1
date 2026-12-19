"""FastAPI route handlers for user authentication and account lifecycle."""

from __future__ import annotations

import logging
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session as DBSession

from clauseguard.api.deps import get_cfg, get_db, get_store
from clauseguard.auth.csrf import clear_csrf_cookie, generate_csrf_token, set_csrf_cookie
from clauseguard.auth.deps import AuthError, get_current_user, is_admin
from clauseguard.auth.invites import consume_invite, find_usable_invite
from clauseguard.auth.mailer import get_mailer
from clauseguard.auth.passwords import (
    check_needs_rehash,
    hash_password,
    validate_password,
    verify_dummy_password,
    verify_password,
)
from clauseguard.auth.rate_limit import RateLimiter, get_client_ip, rate_limit_response
from clauseguard.auth.schemas import (
    ChangePasswordRequest,
    CSRFResponse,
    DeleteAccountRequest,
    GenericMessageResponse,
    LoginRequest,
    RequestPasswordResetRequest,
    ResendVerificationRequest,
    ResetPasswordRequest,
    RevokeSessionsResponse,
    SignupRequest,
    UserResponse,
    VerifyEmailRequest,
)
from clauseguard.auth.security import generate_secure_token, hash_token
from clauseguard.auth.sessions import (
    clear_session_cookie,
    create_session,
    get_session_and_user_by_token,
    revoke_all_user_sessions,
    revoke_other_user_sessions,
    revoke_session_by_token,
    rotate_session,
    set_session_cookie,
)
from clauseguard.config import Settings
from clauseguard.db.models import Document, EmailToken, Session, User
from clauseguard.schemas.api import ErrorResponse
from clauseguard.storage.file_store import FileStore

logger = logging.getLogger("clauseguard.api.auth_routes")

auth_router = APIRouter(prefix="/v1/auth", tags=["Authentication"])

GENERIC_EMAIL_DISPATCH_MESSAGE = "If that email can be used, we sent a message."


def _deliver_mail(send: Callable[[str, str], None], to: str, token: str, kind: str) -> None:
    """Send one email after the response has gone out. Failures are logged, never raised."""
    try:
        send(to, token)
    except Exception as exc:  # noqa: BLE001 - background task: nothing above it to raise to
        logger.error("Failed to send %s email: %s", kind, type(exc).__name__)


def _send_mail_later(
    tasks: BackgroundTasks, send: Callable[[str, str], None], to: str, token: str, kind: str
) -> None:
    """Queue mail as a background task.

    Sending inside the request made known accounts measurably slower than unknown
    ones (SMTP round trip) and let an SMTP failure change the response body, both
    of which reveal whether an email is registered.
    """
    tasks.add_task(_deliver_mail, send, to, token, kind)


def _err(code: str, detail: str, status: int, reason: str | None = None) -> JSONResponse:
    content = ErrorResponse(error=code, detail=detail, reason=reason).model_dump(exclude_none=True)
    return JSONResponse(
        status_code=status,
        content=content,
    )


# ---------------------------------------------------------------------------
# GET /v1/auth/csrf
# ---------------------------------------------------------------------------


@auth_router.get("/csrf", response_model=CSRFResponse)
def get_csrf_token(
    cfg: Annotated[Settings, Depends(get_cfg)],
) -> JSONResponse:
    """Issue a new CSRF token and set the double-submit cookie."""
    token = generate_csrf_token()
    res = JSONResponse(
        status_code=200,
        content=CSRFResponse(csrf_token=token).model_dump(),
    )
    set_csrf_cookie(res, token, cfg)
    return res


# ---------------------------------------------------------------------------
# POST /v1/auth/signup
# ---------------------------------------------------------------------------


@auth_router.post("/signup", response_model=GenericMessageResponse)
def signup(
    req: SignupRequest,
    request: Request,
    db: Annotated[DBSession, Depends(get_db)],
    cfg: Annotated[Settings, Depends(get_cfg)],
    background_tasks: BackgroundTasks,
) -> JSONResponse:
    """Register a new user account.

    Rate limited by client IP. Returns a generic message to prevent enumeration.
    """
    ip = get_client_ip(request)
    limiter = RateLimiter()
    retry_after = limiter.check_signup(ip)
    if retry_after is not None:
        return rate_limit_response(retry_after)

    clean_email = req.email.strip().lower()
    if "@" not in clean_email or len(clean_email) < 3:
        return _err("invalid_email", "A valid email address is required.", 400)

    # Validate password rules
    valid, err_msg, reason = validate_password(req.password, email=clean_email, full_name=req.full_name)
    if not valid:
        return _err("weak_password", err_msg or "Password does not meet requirements.", 400, reason=reason)

    # Checked before the account lookup, so a bad code gives the same answer
    # whether or not the email is registered (no enumeration).
    invite = find_usable_invite(db, req.invite_code) if cfg.beta_invite_required else None
    if cfg.beta_invite_required and invite is None:
        return _err("invalid_invite", "This invite code is not valid or has been used up.", 400)

    # Check if user already exists
    existing = db.execute(
        select(User).where(User.email == clean_email, User.deleted_at.is_(None))
    ).scalar_one_or_none()

    if existing is not None:
        # Enumeration safety: pay the same Argon2 cost as a real signup, send nothing,
        # and return the same body.
        hash_password(req.password)
        return JSONResponse(
            status_code=200,
            content=GenericMessageResponse(message=GENERIC_EMAIL_DISPATCH_MESSAGE).model_dump(),
        )

    # Create new user
    now = datetime.now(UTC)
    email_verified_at = now if not cfg.require_email_verification else None
    user = User(
        id=uuid.uuid4(),
        email=clean_email,
        password_hash=hash_password(req.password),
        full_name=req.full_name.strip() if req.full_name else None,
        email_verified_at=email_verified_at,
        failed_logins=0,
        created_at=now,
    )
    if invite is not None:
        if not consume_invite(db, invite.id):
            db.rollback()
            return _err("invalid_invite", "This invite code is not valid or has been used up.", 400)
        user.invite_code_id = invite.id
    db.add(user)
    db.flush()

    if cfg.require_email_verification:
        raw_token, token_hash = generate_secure_token()
        token_entry = EmailToken(
            id=uuid.uuid4(),
            user_id=user.id,
            purpose="verify",
            token_hash=token_hash,
            expires_at=now + timedelta(hours=24),
        )
        db.add(token_entry)
        db.commit()

        _send_mail_later(
            background_tasks, get_mailer(cfg).send_verification_email, user.email, raw_token, "verification"
        )
    else:
        db.commit()

    return JSONResponse(
        status_code=200,
        content=GenericMessageResponse(message=GENERIC_EMAIL_DISPATCH_MESSAGE).model_dump(),
    )


# ---------------------------------------------------------------------------
# POST /v1/auth/login
# ---------------------------------------------------------------------------


@auth_router.post("/login", response_model=UserResponse)
def login(
    req: LoginRequest,
    request: Request,
    response: Response,
    db: Annotated[DBSession, Depends(get_db)],
    cfg: Annotated[Settings, Depends(get_cfg)],
) -> JSONResponse:
    """Authenticate with email and password and establish a server-side session."""
    ip = get_client_ip(request)
    limiter = RateLimiter()
    clean_email = req.email.strip().lower()

    # 1. Check if locked out
    lock_ttl = limiter.check_login_lockout(clean_email, ip)
    if lock_ttl is not None:
        return rate_limit_response(lock_ttl)

    user = db.execute(
        select(User).where(User.email == clean_email, User.deleted_at.is_(None))
    ).scalar_one_or_none()

    ua = request.headers.get("user-agent")

    # 2. Unknown user: execute dummy hash for timing defense & record failure
    if user is None:
        verify_dummy_password(req.password)
        lock_sec = limiter.record_login_failure(clean_email, ip)
        if lock_sec:
            return rate_limit_response(lock_sec)
        return _err("invalid_credentials", "Invalid email or password.", 401)

    # 3. Check DB lock if any
    now = datetime.now(UTC)
    if user.locked_until and now < user.locked_until:
        remaining = int((user.locked_until - now).total_seconds())
        return rate_limit_response(remaining)

    # 4. Verify password
    if not verify_password(req.password, user.password_hash):
        user.failed_logins += 1
        lock_sec = limiter.record_login_failure(clean_email, ip)
        if lock_sec:
            user.locked_until = now + timedelta(seconds=lock_sec)
            db.commit()
            return rate_limit_response(lock_sec)
        db.commit()
        return _err("invalid_credentials", "Invalid email or password.", 401)

    # 5. Success: reset failures and check rehash
    user.failed_logins = 0
    user.locked_until = None
    if check_needs_rehash(user.password_hash):
        user.password_hash = hash_password(req.password)

    # Create session
    # Never leave a previously presented session alive next to the new one
    # (session fixation / orphaned stolen cookie).
    previous_token = request.cookies.get(cfg.cookie_name)
    if previous_token:
        revoke_session_by_token(db, previous_token)
    _sess, raw_token = create_session(db, user, user_agent=ua, ip=ip)
    limiter.reset_login_failures(clean_email, ip)
    db.commit()

    res = JSONResponse(
        status_code=200,
        content=UserResponse(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            email_verified=user.email_verified_at is not None,
            created_at=user.created_at,
            is_admin=is_admin(user, cfg),
        ).model_dump(mode="json"),
    )
    set_session_cookie(res, raw_token, remember_me=req.remember_me, cfg=cfg)
    set_csrf_cookie(res, generate_csrf_token(), cfg)
    return res


# ---------------------------------------------------------------------------
# POST /v1/auth/logout
# ---------------------------------------------------------------------------


@auth_router.post("/logout", response_model=GenericMessageResponse)
def logout(
    request: Request,
    db: Annotated[DBSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    cfg: Annotated[Settings, Depends(get_cfg)],
) -> JSONResponse:
    """Log out current session and delete the session and CSRF cookies."""
    token = request.cookies.get(cfg.cookie_name)
    if token:
        revoke_session_by_token(db, token)
        db.commit()
    res = JSONResponse(
        status_code=200,
        content=GenericMessageResponse(message="Logged out successfully.").model_dump(),
    )
    clear_session_cookie(res, cfg)
    clear_csrf_cookie(res, cfg)
    return res


# ---------------------------------------------------------------------------
# GET /v1/auth/me
# ---------------------------------------------------------------------------


@auth_router.get("/me", response_model=UserResponse)
def get_me(
    current_user: Annotated[User, Depends(get_current_user)],
    cfg: Annotated[Settings, Depends(get_cfg)],
) -> UserResponse:
    """Retrieve profile and verification status of current user."""
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        email_verified=current_user.email_verified_at is not None,
        created_at=current_user.created_at,
        is_admin=is_admin(current_user, cfg),
    )


# ---------------------------------------------------------------------------
# POST /v1/auth/verify-email
# ---------------------------------------------------------------------------


@auth_router.post("/verify-email", response_model=GenericMessageResponse)
def verify_email(
    req: VerifyEmailRequest,
    db: Annotated[DBSession, Depends(get_db)],
) -> JSONResponse:
    """Verify email address using a single-use verification token."""
    token_hash = hash_token(req.token.strip())
    now = datetime.now(UTC)

    token_entry = db.execute(
        select(EmailToken).where(
            EmailToken.token_hash == token_hash,
            EmailToken.purpose == "verify",
            EmailToken.used_at.is_(None),
        )
    ).scalar_one_or_none()

    if token_entry is None or now >= token_entry.expires_at:
        return _err(
            "token_invalid_or_expired",
            "Verification token is invalid or has expired.",
            400,
        )

    user = db.get(User, token_entry.user_id)
    if user is None or user.deleted_at is not None:
        return _err("user_not_found", "Associated user account not found.", 404)

    token_entry.used_at = now
    user.email_verified_at = now
    db.commit()

    return JSONResponse(
        status_code=200,
        content=GenericMessageResponse(message="Email verified successfully.").model_dump(),
    )


# ---------------------------------------------------------------------------
# POST /v1/auth/resend-verification
# ---------------------------------------------------------------------------


@auth_router.post("/resend-verification", response_model=GenericMessageResponse)
def resend_verification(
    request: Request,
    db: Annotated[DBSession, Depends(get_db)],
    cfg: Annotated[Settings, Depends(get_cfg)],
    background_tasks: BackgroundTasks,
    req: ResendVerificationRequest | None = None,
) -> JSONResponse:
    """Resend email verification token (rate limited: 5 per hour).

    Supports both unauthenticated users (via email in JSON body) and
    authenticated users (via session cookie). Returns the same generic
    response whether or not the account exists to prevent enumeration.
    """
    target_email: str | None = None
    user: User | None = None

    # 1. Try to get user from session if present
    token = request.cookies.get(cfg.cookie_name)
    if token:
        res = get_session_and_user_by_token(db, token)
        if res is not None:
            _sess, user = res
            target_email = user.email

    # 2. If not from session, extract email from body
    if not target_email and req and req.email:
        target_email = req.email.strip().lower()

    if not target_email:
        return _err("invalid_request", "A valid email address is required.", 400)

    # 3. Rate limiting: 5 per hour per email and per IP
    ip = get_client_ip(request)
    limiter = RateLimiter()
    retry_after = limiter.check_resend_verification(target_email, ip)
    if retry_after is not None:
        return rate_limit_response(retry_after)

    # 4. If user not retrieved from session, look up by target_email
    if user is None:
        user = db.execute(
            select(User).where(User.email == target_email, User.deleted_at.is_(None))
        ).scalar_one_or_none()

    # 5. Enumeration safety:
    # If account doesn't exist, or is already verified, return generic success without revealing status
    if user is None or user.email_verified_at is not None:
        return JSONResponse(
            status_code=200,
            content=GenericMessageResponse(message="Verification email sent if eligible.").model_dump(),
        )

    # 6. Account exists and is unverified: invalidate previous tokens and issue a new one
    now = datetime.now(UTC)
    db.execute(
        update(EmailToken)
        .where(
            EmailToken.user_id == user.id,
            EmailToken.purpose == "verify",
            EmailToken.used_at.is_(None),
        )
        .values(used_at=now)
    )

    raw_token, token_hash = generate_secure_token()
    token_entry = EmailToken(
        id=uuid.uuid4(),
        user_id=user.id,
        purpose="verify",
        token_hash=token_hash,
        expires_at=now + timedelta(hours=24),
    )
    db.add(token_entry)
    db.commit()

    _send_mail_later(background_tasks, get_mailer(cfg).send_verification_email, user.email, raw_token, "verification")

    return JSONResponse(
        status_code=200,
        content=GenericMessageResponse(message="Verification email sent if eligible.").model_dump(),
    )


# ---------------------------------------------------------------------------
# POST /v1/auth/request-password-reset
# ---------------------------------------------------------------------------


@auth_router.post("/request-password-reset", response_model=GenericMessageResponse)
def request_password_reset(
    req: RequestPasswordResetRequest,
    request: Request,
    db: Annotated[DBSession, Depends(get_db)],
    cfg: Annotated[Settings, Depends(get_cfg)],
    background_tasks: BackgroundTasks,
) -> JSONResponse:
    """Request a password reset link.

    Rate limited by email and IP. Generic response prevents enumeration.
    """
    clean_email = req.email.strip().lower()
    ip = get_client_ip(request)
    limiter = RateLimiter()

    retry_after = limiter.check_password_reset(clean_email, ip)
    if retry_after is not None:
        return rate_limit_response(retry_after)

    user = db.execute(
        select(User).where(User.email == clean_email, User.deleted_at.is_(None))
    ).scalar_one_or_none()

    if user is not None:
        now = datetime.now(UTC)
        # Invalidate existing reset tokens
        db.execute(
            update(EmailToken)
            .where(
                EmailToken.user_id == user.id,
                EmailToken.purpose == "reset",
                EmailToken.used_at.is_(None),
            )
            .values(used_at=now)
        )

        raw_token, token_hash = generate_secure_token()
        token_entry = EmailToken(
            id=uuid.uuid4(),
            user_id=user.id,
            purpose="reset",
            token_hash=token_hash,
            expires_at=now + timedelta(hours=1),
        )
        db.add(token_entry)
        db.commit()

        _send_mail_later(background_tasks, get_mailer(cfg).send_password_reset_email, user.email, raw_token, "password reset")

    return JSONResponse(
        status_code=200,
        content=GenericMessageResponse(message=GENERIC_EMAIL_DISPATCH_MESSAGE).model_dump(),
    )


# ---------------------------------------------------------------------------
# POST /v1/auth/reset-password
# ---------------------------------------------------------------------------


@auth_router.post("/reset-password", response_model=GenericMessageResponse)
def reset_password(
    req: ResetPasswordRequest,
    db: Annotated[DBSession, Depends(get_db)],
) -> JSONResponse:
    """Reset password using single-use reset token and revoke all user sessions."""
    token_hash = hash_token(req.token.strip())
    now = datetime.now(UTC)

    token_entry = db.execute(
        select(EmailToken).where(
            EmailToken.token_hash == token_hash,
            EmailToken.purpose == "reset",
            EmailToken.used_at.is_(None),
        )
    ).scalar_one_or_none()

    if token_entry is None or now >= token_entry.expires_at:
        return _err(
            "token_invalid_or_expired",
            "Password reset token is invalid or has expired.",
            400,
        )

    user = db.get(User, token_entry.user_id)
    if user is None or user.deleted_at is not None:
        return _err("user_not_found", "Associated user account not found.", 404)

    valid, err_msg, reason = validate_password(req.new_password, email=user.email, full_name=user.full_name)
    if not valid:
        return _err("weak_password", err_msg or "Password does not meet requirements.", 400, reason=reason)

    # Update password, mark token used, and revoke all sessions
    user.password_hash = hash_password(req.new_password)
    user.failed_logins = 0
    user.locked_until = None
    token_entry.used_at = now
    revoke_all_user_sessions(db, user.id)
    db.commit()

    return JSONResponse(
        status_code=200,
        content=GenericMessageResponse(
            message="Password reset successfully. Please log in with your new password."
        ).model_dump(),
    )


# ---------------------------------------------------------------------------
# POST /v1/auth/change-password
# ---------------------------------------------------------------------------


@auth_router.post("/change-password", response_model=GenericMessageResponse)
def change_password(
    req: ChangePasswordRequest,
    request: Request,
    response: Response,
    db: Annotated[DBSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    cfg: Annotated[Settings, Depends(get_cfg)],
) -> JSONResponse:
    """Change account password (requires current password).

    Revokes all other sessions and rotates the current session.
    """
    if not verify_password(req.current_password, current_user.password_hash):
        return _err("invalid_credentials", "Current password is incorrect.", 400)

    valid, err_msg, reason = validate_password(
        req.new_password,
        email=current_user.email,
        full_name=current_user.full_name,
    )
    if not valid:
        return _err("weak_password", err_msg or "Password does not meet requirements.", 400, reason=reason)

    current_user.password_hash = hash_password(req.new_password)

    # Find current session
    token = request.cookies.get(cfg.cookie_name)
    current_sess = None
    if token:
        th = hash_token(token)
        current_sess = db.execute(
            select(Session).where(Session.token_hash == th)
        ).scalar_one_or_none()

    if current_sess is not None:
        # Revoke all other sessions for this user
        db.execute(
            delete(Session).where(
                Session.user_id == current_user.id,
                Session.id != current_sess.id,
            )
        )
        # Rotate current session
        _sess, new_token = rotate_session(
            db,
            current_sess,
            current_user,
            user_agent=request.headers.get("user-agent"),
            ip=get_client_ip(request),
        )
        res = JSONResponse(
            status_code=200,
            content=GenericMessageResponse(message="Password changed successfully.").model_dump(),
        )
        set_session_cookie(res, new_token, cfg=cfg)
    else:
        revoke_all_user_sessions(db, current_user.id)
        res = JSONResponse(
            status_code=200,
            content=GenericMessageResponse(message="Password changed successfully.").model_dump(),
        )
        clear_session_cookie(res, cfg)

    db.commit()
    return res


# ---------------------------------------------------------------------------
# DELETE /v1/auth/account
# ---------------------------------------------------------------------------


@auth_router.delete("/account", status_code=204)
def delete_account(
    req: DeleteAccountRequest,
    db: Annotated[DBSession, Depends(get_db)],
    store: Annotated[FileStore, Depends(get_store)],
    current_user: Annotated[User, Depends(get_current_user)],
    cfg: Annotated[Settings, Depends(get_cfg)],
) -> Response:
    """Permanently delete account, owned documents, findings, sessions, and orphaned files."""
    if not verify_password(req.password, current_user.password_hash):
        raise AuthError(status_code=400, error="invalid_credentials", detail="Password incorrect.")

    # 1. Find all documents owned by user
    user_docs = db.execute(
        select(Document).where(Document.user_id == current_user.id)
    ).scalars().all()

    storage_keys = [d.storage_key for d in user_docs]

    # 2. Delete user row (cascades to documents, findings, feedback, jobs, clauses, sessions, tokens)
    db.delete(current_user)
    db.flush()

    # 3. Check orphaned files in storage
    for key in storage_keys:
        other_refs = db.execute(
            select(func.count(Document.id)).where(Document.storage_key == key)
        ).scalar_one()
        if other_refs == 0:
            store.delete(key)

    db.commit()
    res = Response(status_code=204)
    clear_session_cookie(res, cfg)
    clear_csrf_cookie(res, cfg)
    return res


# ---------------------------------------------------------------------------
# POST /v1/auth/sessions/revoke-others
# ---------------------------------------------------------------------------


@auth_router.post("/sessions/revoke-others", response_model=RevokeSessionsResponse)
def revoke_other_sessions(
    request: Request,
    db: Annotated[DBSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    cfg: Annotated[Settings, Depends(get_cfg)],
) -> RevokeSessionsResponse:
    """Sign out every other device; the session making this request stays signed in."""
    current_token = request.cookies.get(cfg.cookie_name, "")
    revoked = revoke_other_user_sessions(db, current_user.id, current_token)
    db.commit()
    logger.info("Revoked %d other sessions for user %s", revoked, current_user.id)
    return RevokeSessionsResponse(revoked=revoked)
