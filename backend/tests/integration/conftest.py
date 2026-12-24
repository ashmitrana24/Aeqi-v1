"""Integration test fixtures with database truncation and isolated Redis streams."""

from __future__ import annotations

import uuid
from collections.abc import Generator
from pathlib import Path
from typing import Any

import pytest
import redis
from fastapi.testclient import TestClient
from sqlalchemy import text

from clauseguard.api.main import create_app
from clauseguard.config import Settings, get_settings
from clauseguard.db.session import _get_engine
from clauseguard.storage.file_store import FileStore


@pytest.fixture(scope="session", autouse=True)
def _test_database() -> None:
    """Create the dedicated test database if missing and migrate it to head."""
    from alembic.config import Config
    from sqlalchemy import create_engine
    from sqlalchemy.engine import make_url

    from alembic import command

    url = make_url(get_settings().database_url)
    assert url.database and url.database.endswith("_test"), f"not a test database: {url.database}"
    admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        exists = conn.execute(text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": url.database}).scalar()
        if not exists:
            conn.execute(text(f'CREATE DATABASE "{url.database}"'))
    admin.dispose()

    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "alembic"))
    cfg.set_main_option("sqlalchemy.url", url.render_as_string(hide_password=False))
    command.upgrade(cfg, "head")


@pytest.fixture(autouse=True)
def clean_db() -> Generator[None, None, None]:
    """Truncate all existing application tables before each integration test."""
    from sqlalchemy import inspect
    engine = _get_engine()
    # Last line of defence: never truncate a non-test database.
    assert engine.url.database and engine.url.database.endswith("_test"), (
        f"Refusing to truncate non-test database {engine.url.database!r}"
    )
    candidate_tables = [
        "messages", "conversations", "findings", "finding_feedback", "analysis_runs",
        "clause_labels", "document_attributes", "risk_summaries", "clause_risk_summaries", "clauses", "pages",
        "jobs", "documents", "email_tokens", "sessions", "invite_codes", "beta_feedback", "users"
    ]
    def _truncate() -> None:
        insp = inspect(engine)
        existing = set(insp.get_table_names())
        to_truncate = [t for t in candidate_tables if t in existing]
        if to_truncate:
            with engine.begin() as conn:
                conn.execute(text(f"TRUNCATE TABLE {', '.join(to_truncate)} CASCADE"))

        try:
            cfg = get_settings()
            r = redis.Redis.from_url(cfg.redis_url, decode_responses=True)
            rl_keys = r.keys("cg:rl:*")
            if rl_keys:
                r.delete(*rl_keys)
        except Exception:
            pass

    _truncate()
    yield
    _truncate()


@pytest.fixture
def test_cfg(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Settings:
    """Return Settings with unique stream name, consumer group, and tmp storage dir."""
    unique = uuid.uuid4().hex[:8]
    stream_name = f"cg:jobs:test_{unique}"
    group_name = f"cg-workers-test_{unique}"
    dead_stream = f"cg:jobs:dead:test_{unique}"
    storage_dir = str(tmp_path / "storage")

    monkeypatch.setenv("REDIS_STREAM", stream_name)
    monkeypatch.setenv("REDIS_CONSUMER_GROUP", group_name)
    monkeypatch.setenv("REDIS_DEAD_STREAM", dead_stream)
    monkeypatch.setenv("STORAGE_DIR", storage_dir)
    monkeypatch.setenv("REQUEUE_AFTER_SECONDS", "2")
    monkeypatch.setenv("SWEEPER_INTERVAL_SECONDS", "1")
    monkeypatch.setenv("BACKOFF_BASE_SECONDS", "0.05")
    monkeypatch.setenv("BACKOFF_CAP_SECONDS", "1.0")
    monkeypatch.setenv("MAIL_BACKEND", "console")
    monkeypatch.setenv("MAIL_STORAGE_DIR", str(tmp_path / "mails"))

    from clauseguard.config import reset_settings
    reset_settings()
    cfg = get_settings()
    yield cfg
    reset_settings()


@pytest.fixture
def redis_client(test_cfg: Settings) -> Generator[redis.Redis, None, None]:
    """Provide Redis client and clean up test streams after test."""
    client: redis.Redis = redis.Redis.from_url(test_cfg.redis_url, decode_responses=True)
    yield client
    try:
        client.delete(test_cfg.redis_stream)
        client.delete(test_cfg.redis_dead_stream)
    except Exception:
        pass


@pytest.fixture
def file_store(test_cfg: Settings) -> FileStore:
    return FileStore(test_cfg.storage_dir)


@pytest.fixture
def test_user() -> Generator[Any, None, None]:
    """Create a verified test user in the clean database."""
    from datetime import UTC, datetime

    from clauseguard.auth.passwords import hash_password
    from clauseguard.db.models import User
    from clauseguard.db.session import get_session

    with get_session() as session:
        user = User(
            email="testuser@example.com",
            password_hash=hash_password("Password123!Valid"),
            email_verified_at=datetime.now(UTC),
        )
        session.add(user)
        session.commit()
        session.refresh(user)
        yield user


@pytest.fixture
def client(
    test_cfg: Settings,
    file_store: FileStore,
    test_user: Any,
) -> Generator[TestClient, None, None]:
    from clauseguard.auth.csrf import generate_csrf_token
    from clauseguard.auth.sessions import create_session
    from clauseguard.db.session import get_session

    app = create_app()
    with TestClient(app, base_url="http://localhost:3000") as test_client:
        with get_session() as s:
            _sess, raw_session_token = create_session(s, test_user)

        csrf_token = generate_csrf_token()
        test_client.cookies.set("cg_session", raw_session_token)
        test_client.cookies.set("cg_csrf", csrf_token)
        test_client.headers.update({
            "Origin": "http://localhost:3000",
            "X-CSRF-Token": csrf_token,
        })
        yield test_client

