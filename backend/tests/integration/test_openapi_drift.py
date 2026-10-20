"""Integration test verifying OpenAPI spec includes and accurately documents all auth endpoints."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from clauseguard.api.main import create_app

EXPECTED_AUTH_ENDPOINTS = {
    ("/v1/auth/csrf", "get"),
    ("/v1/auth/signup", "post"),
    ("/v1/auth/login", "post"),
    ("/v1/auth/logout", "post"),
    ("/v1/auth/me", "get"),
    ("/v1/auth/verify-email", "post"),
    ("/v1/auth/resend-verification", "post"),
    ("/v1/auth/request-password-reset", "post"),
    ("/v1/auth/reset-password", "post"),
    ("/v1/auth/change-password", "post"),
    ("/v1/auth/account", "delete"),
}


@pytest.mark.integration
def test_openapi_spec_accurately_reflects_all_auth_endpoints() -> None:
    app = create_app()
    with TestClient(app) as client:
        res = client.get("/openapi.json")
        assert res.status_code == 200
        schema = res.json()

    assert "paths" in schema
    paths = schema["paths"]

    for path, method in EXPECTED_AUTH_ENDPOINTS:
        assert path in paths, f"Path {path} missing from OpenAPI specification"
        assert method in paths[path], f"Method {method.upper()} for {path} missing from OpenAPI specification"

        endpoint_def = paths[path][method]
        assert "200" in endpoint_def["responses"] or "204" in endpoint_def["responses"], (
            f"Success response (200 or 204) missing for {method.upper()} {path}"
        )

        tags = endpoint_def.get("tags", [])
        assert "Authentication" in tags, f"Expected 'Authentication' tag for {method.upper()} {path}, found: {tags}"
