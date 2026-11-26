"""Gate test: Ensure all application routes require authentication unless explicitly allowlisted."""

from __future__ import annotations

from fastapi.routing import APIRoute

from clauseguard.api.main import create_app
from clauseguard.auth.deps import get_current_user, get_verified_user

PUBLIC_ALLOWLIST = {
    "/healthz",
    "/v1/finding-types",
    "/v1/llm/status",
    "/v1/auth/signup",
    "/v1/auth/login",
    "/v1/auth/csrf",
    "/v1/auth/request-password-reset",
    "/v1/auth/reset-password",
    "/v1/auth/verify-email",
    "/v1/auth/resend-verification",
    "/docs",
    "/docs/oauth2-redirect",
    "/redoc",
    "/openapi.json",
}


def _check_dependant(dependant) -> bool:
    if dependant.call in (get_current_user, get_verified_user):
        return True
    for sub in dependant.dependencies:
        if _check_dependant(sub):
            return True
    return False


def _get_all_routes(routes) -> list[APIRoute]:
    collected: list[APIRoute] = []
    for r in routes:
        if isinstance(r, APIRoute):
            collected.append(r)
        elif hasattr(r, "original_router") and hasattr(r.original_router, "routes"):
            collected.extend(_get_all_routes(r.original_router.routes))
        elif hasattr(r, "routes"):
            collected.extend(_get_all_routes(r.routes))
    return collected


def test_every_non_public_route_requires_auth() -> None:
    app = create_app()
    routes = _get_all_routes(app.routes)
    assert len(routes) > 0, "No APIRoutes found in application"

    unprotected_routes = []
    for route in routes:
        path = route.path
        if path in PUBLIC_ALLOWLIST:
            continue

        if not _check_dependant(route.dependant):
            unprotected_routes.append(f"{route.methods} {path}")

    assert not unprotected_routes, (
        f"The following routes are neither on the public allowlist nor protected by "
        f"get_current_user or get_verified_user: {unprotected_routes}"
    )
