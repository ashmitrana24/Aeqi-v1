"""FastAPI application factory for ClauseGuard.

Configures secure email and password authentication, per-user data isolation,
CSRF double-submit protection, and security headers.
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from clauseguard.api.admin_routes import admin_router
from clauseguard.api.ask_routes import ask_router
from clauseguard.api.auth_routes import auth_router
from clauseguard.api.compare_routes import compare_router
from clauseguard.api.feedback_routes import feedback_router
from clauseguard.api.request_id import HEADER as REQUEST_ID_HEADER
from clauseguard.api.request_id import RequestIdMiddleware
from clauseguard.api.routes import router
from clauseguard.auth.deps import AuthError
from clauseguard.auth.mailer import validate_mail_startup
from clauseguard.auth.middleware import CSRFMiddleware, SecurityHeadersMiddleware
from clauseguard.config import get_settings
from clauseguard.logging_setup import configure_logging
from clauseguard.schemas.api import ErrorResponse

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    configure_logging()
    cfg = get_settings()

    # Startup security check for production
    if cfg.is_production:
        if (
            not cfg.secret_key
            or cfg.secret_key == "insecure-dev-secret-key-clauseguard-replace"
            or "insecure" in cfg.secret_key.lower()
        ):
            raise RuntimeError(
                "CRITICAL SECURITY ERROR: SECRET_KEY must be securely configured in production."
            )
        if not cfg.cookie_secure:
            raise RuntimeError(
                "CRITICAL SECURITY ERROR: Session cookies must have Secure flag enabled in production."
            )

    # Validate CORS origins: never allow '*' with credentials
    cors_origins = cfg.cors_origins_list
    if "*" in cors_origins:
        raise RuntimeError(
            "CRITICAL SECURITY ERROR: Wildcard '*' CORS origin is not permitted with credentials enabled."
        )

    validate_mail_startup(cfg)

    # Interactive docs and the schema map every endpoint: dev only.
    docs_on = not cfg.is_shared_deployment
    app = FastAPI(
        title="Aeqi",
        description="Contract integrity and risk analysis platform",
        version="0.3.0",
        docs_url="/docs" if docs_on else None,
        redoc_url="/redoc" if docs_on else None,
        openapi_url="/openapi.json" if docs_on else None,
    )

    # Middleware execution order in Starlette:
    # Requests: RequestId -> SecurityHeaders -> CSRF -> CORS -> Router
    # Responses: Router -> CORS -> CSRF -> SecurityHeaders -> RequestId
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(CSRFMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=["Retry-After", REQUEST_ID_HEADER],
    )
    # Added last, so it runs first and every log line of the request has the id.
    app.add_middleware(RequestIdMiddleware)

    app.include_router(auth_router)
    app.include_router(router)
    app.include_router(ask_router)
    app.include_router(compare_router)
    app.include_router(admin_router)
    app.include_router(feedback_router)

    @app.exception_handler(AuthError)
    async def _auth_err(request: Request, exc: AuthError) -> JSONResponse:
        res = JSONResponse(
            status_code=exc.status_code,
            headers=exc.headers,
            content=ErrorResponse(error=exc.error, detail=exc.detail).model_dump(),
        )
        if exc.status_code == 401:
            cfg = get_settings()
            res.delete_cookie(cfg.cookie_name, path="/")
            res.delete_cookie("cg_csrf", path="/")
        return res

    @app.exception_handler(HTTPException)
    async def _http_exception(request: Request, exc: HTTPException) -> JSONResponse:
        err_code = "unauthorized" if exc.status_code == 401 else (
            "forbidden" if exc.status_code == 403 else (
                "not_found" if exc.status_code == 404 else "http_error"
            )
        )
        return JSONResponse(
            status_code=exc.status_code,
            headers=exc.headers or {},
            content=ErrorResponse(error=err_code, detail=str(exc.detail)).model_dump(),
        )

    @app.exception_handler(404)
    async def _not_found(request: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=404,
            content=ErrorResponse(error="not_found", detail=str(exc)).model_dump(),
        )

    @app.exception_handler(RequestValidationError)
    async def _request_validation(request: Request, exc: RequestValidationError) -> JSONResponse:
        # FastAPI's default handler echoes each invalid "input" back, which can
        # include a password sent in the wrong shape. Report only field and message.
        parts = []
        for err in exc.errors():
            loc = ".".join(str(p) for p in err.get("loc", ()) if p != "body")
            parts.append(f"{loc}: {err.get('msg', 'invalid')}" if loc else str(err.get("msg", "invalid")))
        return JSONResponse(
            status_code=422,
            content=ErrorResponse(error="validation_error", detail="; ".join(parts) or "Invalid request.").model_dump(),
        )

    @app.exception_handler(422)
    async def _unprocessable(request: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=ErrorResponse(error="validation_error", detail=str(exc)).model_dump(),
        )

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception) -> JSONResponse:
        # Log the real error once, with the request id; the client gets only the id.
        rid = getattr(request.state, "request_id", "-")
        logger.error(
            "request.failed %s %s", request.method, request.url.path,
            exc_info=exc, extra={"request_id": rid},
        )
        return JSONResponse(
            status_code=500,
            headers={REQUEST_ID_HEADER: rid},
            content=ErrorResponse(
                error="internal_error", detail=f"Something went wrong. Request id: {rid}"
            ).model_dump(),
        )

    return app


app = create_app()
