"""Ask/Compare rate limits must be shared state (Redis), not per-process memory.

A second Python process stands in for an API restart or another worker.
"""

from __future__ import annotations

import subprocess
import sys
import uuid
from pathlib import Path

import pytest
from fastapi import HTTPException

from clauseguard.api.ask_routes import check_document_rate_limit
from clauseguard.api.compare_routes import check_compare_rate_limit

SRC = str(Path(__file__).resolve().parents[2] / "src")


def _other_process(code: str) -> int:
    """Run code in a fresh interpreter; exit 42 if it raised a 429."""
    wrapped = (
        "import sys, uuid; sys.path.insert(0, %r)\n"
        "from fastapi import HTTPException\n"
        "try:\n" + "".join(f"    {ln}\n" for ln in code.splitlines()) +
        "except HTTPException as e:\n    sys.exit(42 if e.status_code == 429 else 1)\n"
    ) % SRC
    return subprocess.run([sys.executable, "-c", wrapped], timeout=60).returncode


def test_ask_limit_shared_across_processes() -> None:
    user, doc = uuid.uuid4(), uuid.uuid4()
    for _ in range(3):
        check_document_rate_limit(user, doc, max_per_min=3)
    rc = _other_process(
        "from clauseguard.api.ask_routes import check_document_rate_limit\n"
        f"check_document_rate_limit(uuid.UUID('{user}'), uuid.UUID('{doc}'), max_per_min=3)"
    )
    assert rc == 42, "4th Ask in another process was not rate limited"


def test_compare_limit_shared_across_processes() -> None:
    user = uuid.uuid4()
    for _ in range(2):
        check_compare_rate_limit(user, max_per_min=2)
    rc = _other_process(
        "from clauseguard.api.compare_routes import check_compare_rate_limit\n"
        f"check_compare_rate_limit(uuid.UUID('{user}'), max_per_min=2)"
    )
    assert rc == 42, "3rd compare in another process was not rate limited"


def test_retry_after_header_is_window_remaining() -> None:
    user, doc = uuid.uuid4(), uuid.uuid4()
    check_document_rate_limit(user, doc, max_per_min=1)
    with pytest.raises(HTTPException) as exc:
        check_document_rate_limit(user, doc, max_per_min=1)
    assert 1 <= int(exc.value.headers["Retry-After"]) <= 60
