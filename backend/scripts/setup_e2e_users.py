"""E2E Test Account Idempotent Setup & Lockout/Rate-Limit Reset.

Used by Playwright globalSetup to ensure all test accounts exist with verified status
and known passwords using the application's own Argon2id password-hashing path.
Also resets login lockouts and rate-limit counters for these accounts without wiping
sessions or worker stream queues.
"""

from __future__ import annotations

import argparse
import logging
import sys
from datetime import datetime, timezone
import uuid

import redis
from sqlalchemy import func

from clauseguard.auth.passwords import hash_password
from clauseguard.config import get_settings
from clauseguard.db.models import User
from clauseguard.db.session import get_session_factory

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("setup_e2e_users")

# Test accounts used across Playwright E2E specs
E2E_ACCOUNTS = [
    {
        "email": "test@example.com",
        "password": "ValidPassword123!",
        "full_name": "Test User",
    },
    {
        "email": "test_desktop@example.com",
        "password": "ValidPassword123!",
        "full_name": "Test Desktop User",
    },
    {
        "email": "test_mobile@example.com",
        "password": "ValidPassword123!",
        "full_name": "Test Mobile User",
    },
]


def reset_account_rate_limits_and_lockouts(r: redis.Redis, emails: list[str]) -> int:
    """Delete only specific rate-limit and lockout keys for the given accounts.

    Preserves session cookies (cg:sess:*) and queue worker streams.
    """
    deleted = 0
    pipe = r.pipeline()
    for email in emails:
        clean = email.strip().lower()
        patterns = [
            f"cg:rl:login:fail:{clean}:*",
            f"cg:rl:login:lock:{clean}:*",
            f"cg:rl:login:streak:{clean}:*",
            f"cg:rl:reset:email:{clean}",
            f"cg:rl:resend:email:{clean}",
        ]
        for pat in patterns:
            keys = r.keys(pat)
            if keys:
                for k in keys:
                    pipe.delete(k)
                    deleted += 1

    # Also clear IP-based failed login lockouts for localhost/test runner
    ip_keys = r.keys("cg:rl:login:ip_fail:*")
    if ip_keys:
        for k in ip_keys:
            pipe.delete(k)
            deleted += 1

    pipe.execute()
    return deleted


def setup_users(delete_mode: bool = False) -> None:
    session_factory = get_session_factory()
    settings = get_settings()

    # Verify Redis connectivity
    try:
        r = redis.Redis.from_url(settings.redis_url, decode_responses=True)
        r.ping()
    except Exception as exc:
        logger.error("Failed to connect to Redis: %s", exc)
        sys.exit(1)

    with session_factory() as session:
        if delete_mode:
            logger.info("Deleting test accounts to verify repeatability...")
            for acc in E2E_ACCOUNTS:
                u = session.query(User).filter(func.lower(User.email) == acc["email"].lower()).first()
                if u:
                    session.delete(u)
            session.commit()
            logger.info("Test accounts deleted successfully.")
            return

        logger.info("Setting up E2E test accounts idempotently...")
        for acc in E2E_ACCOUNTS:
            email = acc["email"].lower()
            pwd = acc["password"]
            name = acc["full_name"]
            user = session.query(User).filter(func.lower(User.email) == email).first()

            # Hash password using application's Argon2id hasher + pepper
            hashed = hash_password(pwd)

            if user is None:
                user = User(
                    id=uuid.uuid4(),
                    email=email,
                    password_hash=hashed,
                    full_name=name,
                    email_verified_at=datetime.now(timezone.utc),
                    failed_logins=0,
                    locked_until=None,
                    deleted_at=None,
                )
                session.add(user)
                logger.info("Created test user: %s (verified, hashed password)", email)
            else:
                user.password_hash = hashed
                if user.email_verified_at is None:
                    user.email_verified_at = datetime.now(timezone.utc)
                user.failed_logins = 0
                user.locked_until = None
                user.deleted_at = None
                logger.info("Updated existing test user: %s (verified, reset lockouts)", email)

        session.commit()

    # Reset rate limits & lockouts in Redis
    emails = [a["email"] for a in E2E_ACCOUNTS]
    del_cnt = reset_account_rate_limits_and_lockouts(r, emails)
    logger.info("Reset Redis lockout and rate-limit keys (deleted %d keys).", del_cnt)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--delete", action="store_true", help="Delete test accounts instead of creating them")
    args = parser.parse_args()
    setup_users(delete_mode=args.delete)

