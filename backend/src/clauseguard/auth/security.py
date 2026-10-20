"""Cryptographic tokens and hashing utilities."""

from __future__ import annotations

import hashlib
import secrets


def generate_secure_token() -> tuple[str, str]:
    """Generate a random 32-byte URL-safe token and its SHA-256 hash.

    Returns:
        (raw_token, token_hash)
    """
    raw_token = secrets.token_urlsafe(32)
    token_hash = hash_token(raw_token)
    return raw_token, token_hash


def hash_token(raw_token: str) -> str:
    """Compute SHA-256 hex digest of a token."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
