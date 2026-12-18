"""Models and migrations must agree: `alembic check` finds no pending operations."""

from __future__ import annotations

from pathlib import Path

import pytest
from alembic.config import Config

from alembic import command
from clauseguard.config import get_settings


@pytest.mark.integration
def test_models_match_migrations() -> None:
    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "alembic"))
    cfg.set_main_option("sqlalchemy.url", get_settings().database_url)
    command.check(cfg)  # raises if models and migrations differ
