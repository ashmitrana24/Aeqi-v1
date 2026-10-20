"""Unit tests for password validation, argon2id hashing, and pepper."""

from __future__ import annotations

import pytest

from clauseguard.auth.passwords import (
    check_needs_rehash,
    hash_password,
    validate_password,
    verify_password,
)


@pytest.mark.unit
def test_password_length_validation() -> None:
    # Too short (< 12)
    valid, msg, reason = validate_password("Short123!")
    assert not valid
    assert reason == "too_short"
    assert "at least 12 characters" in (msg or "")

    # Valid length (>= 12)
    valid, msg, reason = validate_password("correct-horse-battery-staple-2026")
    assert valid
    assert msg is None
    assert reason is None

    # Too long (> 128)
    valid, msg, reason = validate_password("a" * 129)
    assert not valid
    assert reason == "too_long"
    assert "cannot exceed 128" in (msg or "")


@pytest.mark.unit
def test_password_rejects_common_passwords() -> None:
    # 123456789012 is in common passwords list
    valid, msg, reason = validate_password("123456789012")
    assert not valid
    assert reason == "too_common"
    assert "too common" in (msg or "").lower()

    # password1234 is common
    valid, msg, reason = validate_password("password1234")
    assert not valid
    assert reason == "too_common"
    assert "too common" in (msg or "").lower()


@pytest.mark.unit
def test_password_rejects_email_and_name() -> None:
    # Equal to email
    valid, msg, reason = validate_password("alice@example.com", email="alice@example.com")
    assert not valid
    assert reason == "contains_email_or_name"
    assert "email" in (msg or "").lower()

    # Equal to email local part
    valid, msg, reason = validate_password("alice12345678", email="alice12345678@example.com")
    assert not valid
    assert reason == "contains_email_or_name"
    assert "email" in (msg or "").lower()

    # Equal to full name
    valid, msg, reason = validate_password("Alice Henderson", full_name="Alice Henderson")
    assert not valid
    assert reason == "contains_email_or_name"
    assert "name" in (msg or "").lower()


@pytest.mark.unit
def test_argon2id_hashing_and_verification() -> None:
    pwd = "super-secure-unique-passphrase-2026"
    pw_hash = hash_password(pwd)
    assert pw_hash.startswith("$argon2id$")

    # Correct password verifies
    assert verify_password(pwd, pw_hash)

    # Wrong password fails
    assert not verify_password("wrong-password-phrase-2026", pw_hash)


@pytest.mark.unit
def test_pepper_hashing_and_verification() -> None:
    pwd = "super-secure-unique-passphrase-2026"
    pepper = "topsecretpepper123"

    pw_hash = hash_password(pwd, pepper=pepper)
    assert verify_password(pwd, pw_hash, pepper=pepper)

    # Wrong pepper fails
    assert not verify_password(pwd, pw_hash, pepper="wrongpepper")
    # Missing pepper fails
    assert not verify_password(pwd, pw_hash, pepper=None)


@pytest.mark.unit
def test_check_needs_rehash() -> None:
    pwd = "super-secure-unique-passphrase-2026"
    pw_hash = hash_password(pwd)
    # With same parameters, rehash is not needed
    assert not check_needs_rehash(pw_hash)
