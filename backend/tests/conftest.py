"""Global test configuration and fixtures."""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Ensure src is on Python path
src_dir = Path(__file__).parent.parent / "src"
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))


# Tests must never touch the app's database or Redis: integration fixtures TRUNCATE
# every table. Point both at dedicated test targets before any Settings are created
# (env vars beat .env in pydantic-settings). Override with TEST_DATABASE_URL / TEST_REDIS_URL.
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://clauseguard:clauseguard@localhost:5432/clauseguard_test",
)
if not TEST_DATABASE_URL.rsplit("/", 1)[-1].split("?")[0].endswith("_test"):
    raise RuntimeError(f"Refusing to run tests: database name must end with '_test' ({TEST_DATABASE_URL})")
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["REDIS_URL"] = os.environ.get("TEST_REDIS_URL", "redis://localhost:6379/15")

# Tests must never call a real model or send real mail, whatever .env says.
os.environ["LLM_PROVIDER"] = "fake"
os.environ["MAIL_BACKEND"] = "console"
