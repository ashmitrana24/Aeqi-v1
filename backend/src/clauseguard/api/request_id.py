"""Request ids: one id per HTTP request, in every log line and the response header.

A caller may send its own ``X-Request-ID``. It is kept only if it is short and
plain (letters, digits, '-', '_'); anything else is replaced, so a header can
never inject text into logs or responses.
"""

from __future__ import annotations

import re
import uuid

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from clauseguard.logging_setup import request_id_var

HEADER = "X-Request-ID"
_SAFE = re.compile(r"[A-Za-z0-9_-]{1,64}")


def _pick_id(scope: Scope) -> str:
    for name, value in scope.get("headers", ()):
        if name == b"x-request-id":
            candidate = value.decode("latin-1")
            if _SAFE.fullmatch(candidate):
                return candidate
            break
    return uuid.uuid4().hex


class RequestIdMiddleware:
    """Pure ASGI middleware, so streaming responses keep working."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        rid = _pick_id(scope)
        # Unhandled errors are rendered outside this middleware, after the
        # contextvar is reset, so the 500 handler reads the id from request.state.
        scope.setdefault("state", {})["request_id"] = rid
        token = request_id_var.set(rid)

        async def send_with_id(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = [(k, v) for k, v in message.get("headers", []) if k != b"x-request-id"]
                headers.append((b"x-request-id", rid.encode("latin-1")))
                message["headers"] = headers
            await send(message)

        try:
            await self.app(scope, receive, send_with_id)
        finally:
            request_id_var.reset(token)
