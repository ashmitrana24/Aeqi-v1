"""Argon2id password hashing, validation, and enumeration timing defense."""

from __future__ import annotations

import logging
from pathlib import Path

from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from clauseguard.config import get_settings

logger = logging.getLogger("clauseguard.auth.passwords")

# OWASP recommended parameters for Argon2id
_hasher = PasswordHasher(
    time_cost=2,
    memory_cost=65536,  # 64 MB
    parallelism=1,
    hash_len=32,
    type=Type.ID,
)

_COMMON_PASSWORDS_FILE = Path(__file__).parent / "common_passwords.txt"
_COMMON_PASSWORDS: set[str] = set()


def _load_common_passwords() -> set[str]:
    global _COMMON_PASSWORDS
    if not _COMMON_PASSWORDS and _COMMON_PASSWORDS_FILE.exists():
        try:
            with open(_COMMON_PASSWORDS_FILE, encoding="utf-8", errors="ignore") as f:
                _COMMON_PASSWORDS = {line.strip().lower() for line in f if line.strip()}
        except OSError as exc:
            logger.warning("Failed to load common passwords list: %s", exc)
    return _COMMON_PASSWORDS


# Initialize set
_load_common_passwords()


def _apply_pepper(password: str, pepper: str | None) -> str:
    if pepper:
        return f"{password}{pepper}"
    return password


# Pre-compute a dummy hash for constant-time failure response on unknown emails
_DUMMY_HASH: str = _hasher.hash(_apply_pepper("clauseguard-dummy-timing-password", get_settings().pepper))


def validate_password(
    password: str,
    email: str | None = None,
    full_name: str | None = None,
) -> tuple[bool, str | None, str | None]:
    """Validate password rules:

    - Min 12, max 128 characters
    - No composition rules
    - Reject common passwords
    - Reject equal to email or name
    Returns (is_valid, human_message, reason_code).
    """
    if len(password) < 12:
        return False, "Password must be at least 12 characters long.", "too_short"
    if len(password) > 128:
        return False, "Password cannot exceed 128 characters.", "too_long"

    pwd_lower = password.strip().lower()

    if email:
        email_clean = email.strip().lower()
        if pwd_lower == email_clean:
            return False, "Password cannot be equal to your email address.", "contains_email_or_name"
        email_user = email_clean.split("@")[0]
        if email_user and len(email_user) >= 3 and (pwd_lower == email_user or email_user in pwd_lower):
            return False, "Password cannot contain your email username.", "contains_email_or_name"

    if full_name:
        name_clean = full_name.strip().lower()
        if name_clean and len(name_clean) >= 3 and (pwd_lower == name_clean or name_clean in pwd_lower):
            return False, "Password cannot contain your name.", "contains_email_or_name"

    common = _load_common_passwords()
    if pwd_lower in common:
        return False, "Password is too common and easily guessed.", "too_common"

    return True, None, None


def hash_password(password: str, pepper: str | None = None) -> str:
    """Hash password using Argon2id with optional pepper."""
    if pepper is None:
        pepper = get_settings().pepper
    return _hasher.hash(_apply_pepper(password, pepper))


def verify_password(password: str, password_hash: str, pepper: str | None = None) -> bool:
    """Verify password against argon2id hash. Returns True on success, False on mismatch."""
    if pepper is None:
        pepper = get_settings().pepper
    try:
        return _hasher.verify(password_hash, _apply_pepper(password, pepper))
    except VerifyMismatchError:
        return False
    except (VerificationError, InvalidHashError) as exc:
        # Type only: messages from the hash library can include the stored hash.
        logger.warning("Error verifying password: %s", type(exc).__name__)
        return False


def verify_dummy_password(password: str, pepper: str | None = None) -> bool:
    """Hash/verify against dummy hash to match response time for unknown users."""
    if pepper is None:
        pepper = get_settings().pepper
    verify_password(password, _DUMMY_HASH, pepper)
    return False


def check_needs_rehash(password_hash: str) -> bool:
    """Return True if argon2id parameters have changed and password needs rehash."""
    try:
        return _hasher.check_needs_rehash(password_hash)
    except InvalidHashError:
        return False
