"""Unit tests for secure token generation and hashing."""

from __future__ import annotations

import hashlib

import pytest

from clauseguard.auth.security import generate_secure_token, hash_token


@pytest.mark.unit
def test_generate_secure_token_length_and_entropy() -> None:
    raw_token, token_hash = generate_secure_token()
    assert len(raw_token) >= 40  # 32 bytes base64url is 43-44 chars
    assert len(token_hash) == 64  # SHA-256 hex digest is 64 hex characters
    expected_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    assert token_hash == expected_hash


@pytest.mark.unit
def test_tokens_are_unique() -> None:
    tokens = {generate_secure_token()[0] for _ in range(100)}
    assert len(tokens) == 100


@pytest.mark.unit
def test_hash_token_deterministic() -> None:
    token = "some_sample_random_token_12345678"
    h1 = hash_token(token)
    h2 = hash_token(token)
    assert h1 == h2
    assert h1 == hashlib.sha256(token.encode("utf-8")).hexdigest()
