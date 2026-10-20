"""Unit tests for user enumeration defense and constant-time dummy verification."""

from __future__ import annotations

import time

import pytest

from clauseguard.api.auth_routes import GENERIC_EMAIL_DISPATCH_MESSAGE
from clauseguard.auth.passwords import hash_password, verify_dummy_password, verify_password


@pytest.mark.unit
def test_dummy_password_timing_defense() -> None:
    """Ensure verifying an unknown user against the dummy hash takes comparable

    time to verifying a real argon2id hash (preventing timing side-channel enumeration).
    """
    real_hash = hash_password("real-user-password-1234")

    # Time real password verification failure
    t0 = time.perf_counter()
    res1 = verify_password("wrong-password-guess", real_hash)
    t_real = time.perf_counter() - t0
    assert not res1

    # Time dummy password verification
    t0 = time.perf_counter()
    res2 = verify_dummy_password("any-password-guess")
    t_dummy = time.perf_counter() - t0
    assert not res2

    # Both must be > 10ms (argon2id computational work)
    assert t_real > 0.010, f"Real verify was suspiciously fast: {t_real:.4f}s"
    assert t_dummy > 0.010, f"Dummy verify was suspiciously fast: {t_dummy:.4f}s"

    # The ratio between real and dummy must be reasonably close (within 3x margin)
    ratio = max(t_real, t_dummy) / min(t_real, t_dummy)
    assert ratio < 3.0, f"Timing discrepancy between real ({t_real:.4f}s) and dummy ({t_dummy:.4f}s)"


@pytest.mark.unit
def test_generic_email_dispatch_messages() -> None:
    """Verify that dispatch messages do not disclose account existence."""
    msg = GENERIC_EMAIL_DISPATCH_MESSAGE
    assert "If that email can be used, we sent a message" in msg
    # Must NOT say "account created", "email already in use", or "user found"
    assert "already" not in msg.lower()
    assert "found" not in msg.lower()
    assert "created" not in msg.lower()
