"""Security headers and CSRF middleware for FastAPI."""

from __future__ import annotations

from collections.abc import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from clauseguard.auth.csrf import validate_csrf
from clauseguard.config import get_settings


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Enforces strict security headers suitable for an API."""

    async def dispatch(self, request: Request, call_next: Callable[[Request], Response]) -> Response:
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["X-Frame-Options"] = "DENY"

        path = request.url.path
        if path in ("/docs", "/redoc", "/openapi.json") or path.startswith(("/docs/", "/redoc/")):
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                "img-src 'self' data: https://fastapi.tiangolo.com; "
                "connect-src 'self' http://localhost:8000; "
                "frame-ancestors 'none'"
            )
        else:
            response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
        return response


class CSRFMiddleware(BaseHTTPMiddleware):
    """Enforces CSRF double-submit token and Origin validation on state-changing methods."""

    async def dispatch(self, request: Request, call_next: Callable[[Request], Response]) -> Response:
        cfg = get_settings()
        csrf_err = validate_csrf(request, cfg)
        if csrf_err is not None:
            return csrf_err
        return await call_next(request)
