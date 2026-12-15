"""Session cookies must be Secure on any shared deployment, not only production."""

from __future__ import annotations

import pytest

from clauseguard.config import Settings


@pytest.mark.parametrize("env", ["production", "beta", "staging", "shared"])
def test_cookie_secure_on_shared(env: str) -> None:
    assert Settings(env=env, session_cookie_secure=None).cookie_secure is True


def test_cookie_secure_beta_mode_flag() -> None:
    assert Settings(env="dev", beta_mode=True, session_cookie_secure=None).cookie_secure is True


def test_cookie_not_secure_in_dev() -> None:
    assert Settings(env="dev", session_cookie_secure=None).cookie_secure is False


def test_explicit_override_wins() -> None:
    assert Settings(env="beta", session_cookie_secure=False).cookie_secure is False
