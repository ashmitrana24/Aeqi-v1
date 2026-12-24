"""The suite must stay offline even when backend/.env configures a real provider."""

import pytest

from clauseguard.config import Settings
from clauseguard.llm import get_provider
from clauseguard.llm.fake import FakeProvider


@pytest.mark.unit
def test_default_test_settings_never_reach_a_real_service() -> None:
    cfg = Settings()
    assert isinstance(get_provider(cfg), FakeProvider)
    assert cfg.mail_backend == "console"
