"""Double-submit CSRF token validation and Origin/Referer verification."""

from __future__ import annotations

import hmac
import logging
import secrets
from urllib.parse import urlparse

from fastapi import Request, Response
from fastapi.responses import JSONResponse

from clauseguard.config import Settings, get_settings
from clauseguard.schemas.api import ErrorResponse

logger = logging.getLogger("clauseguard.auth.csrf")

# State-changing HTTP methods requiring CSRF protection
STATE_CHANGING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}

# Explicitly exempt endpoints for double-submit header (still require Origin check)
CSRF_EXEMPT_PATHS = {
    "/v1/auth/login",
    "/v1/auth/signup",
    "/v1/auth/request-password-reset",
    "/v1/auth/csrf",
}


def generate_csrf_token() -> str:
    """Generate a random 32-byte hex CSRF token."""
    return secrets.token_hex(32)


def set_csrf_cookie(response: Response, token: str, cfg: Settings | None = None) -> None:
    """Set the double-submit CSRF cookie (must be readable by JS to send in X-CSRF-Token)."""
    if cfg is None:
        cfg = get_settings()
    response.set_cookie(
        key=cfg.csrf_cookie_name,
        value=token,
        httponly=False,  # Client needs to read and echo in X-CSRF-Token header
        secure=cfg.cookie_secure,
        samesite="lax",
        path="/",
    )


def clear_csrf_cookie(response: Response, cfg: Settings | None = None) -> None:
    """Clear the CSRF cookie on logout or session reset."""
    if cfg is None:
        cfg = get_settings()
    response.delete_cookie(
        key=cfg.csrf_cookie_name,
        path="/",
        secure=cfg.cookie_secure,
        samesite="lax",
    )


def _extract_origin(request: Request) -> str | None:
    """Extract and normalize Origin from request, falling back to Referer."""
    origin = request.headers.get("origin")
    if origin:
        return origin.strip().rstrip("/")
    referer = request.headers.get("referer")
    if referer:
        parsed = urlparse(referer)
        if parsed.scheme and parsed.netloc:
            return f"{parsed.scheme}://{parsed.netloc}".rstrip("/")
    return None


def validate_origin(request: Request, cfg: Settings) -> bool:
    """Validate that request Origin/Referer matches one of CORS_ALLOWED_ORIGINS."""
    request_origin = _extract_origin(request)
    if not request_origin:
        return False

    allowed_origins = [o.rstrip("/") for o in cfg.cors_origins_list]
    return request_origin in allowed_origins


def validate_csrf(request: Request, cfg: Settings | None = None) -> JSONResponse | None:
    """Validate CSRF on incoming requests.

    Returns JSONResponse(403) on failure, or None on success.
    """
    if request.method not in STATE_CHANGING_METHODS:
        return None

    if cfg is None:
        cfg = get_settings()

    path = request.url.path.rstrip("/")

    # 1. State-changing requests must have valid Origin / Referer
    if not validate_origin(request, cfg):
        logger.warning(
            "CSRF rejected: Invalid or missing Origin/Referer for %s %s (headers: origin=%r, referer=%r)",
            request.method,
            path,
            request.headers.get("origin"),
            request.headers.get("referer"),
        )
        return JSONResponse(
            status_code=403,
            content=ErrorResponse(
                error="csrf_failed",
                detail="Invalid or missing request Origin.",
            ).model_dump(),
        )

    # 2. Check if exempt from double-submit token
    if path in CSRF_EXEMPT_PATHS:
        return None

    # Unauthenticated calls to resend-verification (no session cookie) are exempt from double-submit
    # (Origin validation has already passed in step 1)
    if path in ("/v1/auth/resend-verification", "/api/v1/auth/resend-verification") and not request.cookies.get(cfg.cookie_name):
        return None

    # 3. Double-submit token check
    csrf_header = request.headers.get("X-CSRF-Token")
    csrf_cookie = request.cookies.get(cfg.csrf_cookie_name)

    if not csrf_header or not csrf_cookie:
        logger.warning(
            "CSRF rejected: Missing token for %s %s (header=%s, cookie=%s)",
            request.method,
            path,
            bool(csrf_header),
            bool(csrf_cookie),
        )
        return JSONResponse(
            status_code=403,
            content=ErrorResponse(
                error="csrf_failed",
                detail="Missing CSRF token header or cookie.",
            ).model_dump(),
        )

    if not hmac.compare_digest(csrf_header, csrf_cookie):
        logger.warning("CSRF rejected: Mismatched token for %s %s", request.method, path)
        return JSONResponse(
            status_code=403,
            content=ErrorResponse(
                error="csrf_failed",
                detail="CSRF token mismatch.",
            ).model_dump(),
        )

    return None
