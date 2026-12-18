"""Redis-backed rate limiting with sliding windows and exponential lockout."""

from __future__ import annotations

import logging

import redis
from fastapi import Request
from fastapi.responses import JSONResponse

from clauseguard.config import get_settings
from clauseguard.schemas.api import ErrorResponse

logger = logging.getLogger("clauseguard.auth.rate_limit")

FIXED_RATE_LIMIT_MESSAGE = "Too many requests. Please try again later."


def get_redis_client() -> redis.Redis:  # type: ignore[type-arg]
    """Return a Redis client instance from settings."""
    cfg = get_settings()
    return redis.Redis.from_url(cfg.redis_url, decode_responses=True)


def get_client_ip(request: Request) -> str:
    """Extract client IP address safely from request.

    X-Forwarded-For is client-controlled, so it is only read when
    TRUSTED_PROXY_COUNT proxies are known to append to it; the entry that the
    outermost trusted proxy appended is parts[-count].
    """
    trusted = get_settings().trusted_proxy_count
    forwarded = request.headers.get("x-forwarded-for")
    if trusted > 0 and forwarded:
        parts = [p.strip() for p in forwarded.split(",") if p.strip()]
        if len(parts) >= trusted:
            return parts[-trusted]
    if request.client and request.client.host:
        return request.client.host
    return "127.0.0.1"


def rate_limit_response(retry_after: int) -> JSONResponse:
    """Construct standard HTTP 429 response with Retry-After header."""
    return JSONResponse(
        status_code=429,
        headers={"Retry-After": str(max(1, retry_after))},
        content=ErrorResponse(
            error="rate_limited",
            detail=FIXED_RATE_LIMIT_MESSAGE,
        ).model_dump(),
    )


class RateLimiter:
    """Redis-backed rate limiting utilities."""

    def __init__(self, r: redis.Redis | None = None) -> None:  # type: ignore[type-arg]
        self._r = r or get_redis_client()

    def check_fixed_window(self, key: str, max_requests: int, window_seconds: int) -> int | None:
        """Fixed/sliding window counter.

        Returns None if allowed, or retry_after seconds if limit exceeded.
        """
        pipe = self._r.pipeline()
        pipe.incr(key)
        pipe.ttl(key)
        results = pipe.execute()
        count = results[0]
        ttl = results[1]

        if ttl == -1 or ttl == -2:
            self._r.expire(key, window_seconds)
            ttl = window_seconds

        if count > max_requests:
            return max(1, ttl)
        return None

    # 1. Signups: 10 per IP per hour
    def check_signup(self, ip: str) -> int | None:
        key = f"cg:rl:signup:{ip}"
        return self.check_fixed_window(key, max_requests=10, window_seconds=3600)

    # 2. Reset requests: 5 per email and 5 per IP per hour
    def check_password_reset(self, email: str, ip: str) -> int | None:
        clean_email = email.strip().lower()
        key_email = f"cg:rl:reset:email:{clean_email}"
        retry_email = self.check_fixed_window(key_email, max_requests=5, window_seconds=3600)
        if retry_email:
            return retry_email

        key_ip = f"cg:rl:reset:ip:{ip}"
        return self.check_fixed_window(key_ip, max_requests=5, window_seconds=3600)

    # 3. Verification resends: 5 per email and 5 per IP per hour
    def check_resend_verification(self, email: str, ip: str) -> int | None:
        clean_email = email.strip().lower()
        key_email = f"cg:rl:resend:email:{clean_email}"
        retry_email = self.check_fixed_window(key_email, max_requests=5, window_seconds=3600)
        if retry_email:
            return retry_email

        key_ip = f"cg:rl:resend:ip:{ip}"
        return self.check_fixed_window(key_ip, max_requests=5, window_seconds=3600)

    # 4. Login attempts & lockout
    def check_login_lockout(self, email: str, ip: str) -> int | None:
        """Check if email+IP or IP is currently locked out from logging in.

        Returns remaining lock duration in seconds if locked, or None if clear.
        """
        # Separate per-IP limit of 20 failed logins per hour
        ip_fail_key = f"cg:rl:login:ip_fail:{ip}"
        ip_fails = int(self._r.get(ip_fail_key) or 0)
        ip_ttl = self._r.ttl(ip_fail_key)
        if ip_fails >= 20 and ip_ttl > 0:
            return ip_ttl

        clean_email = email.strip().lower()
        lock_key = f"cg:rl:login:lock:{clean_email}:{ip}"
        ttl = self._r.ttl(lock_key)
        if ttl > 0:
            return ttl
        return None

    def record_login_failure(self, email: str, ip: str) -> int | None:
        """Record a failed login attempt for (email + IP) and IP.

        After 5 consecutive failed logins within 15 minutes for (email + IP),
        triggers a lock starting at 15 minutes and doubling on repeat locks up to 1 hour.
        Also tracks a separate per-IP limit of 20 failed logins per hour.
        Returns lock duration in seconds if locked, or None.
        """
        clean_email = email.strip().lower()
        fail_key = f"cg:rl:login:fail:{clean_email}:{ip}"
        lock_key = f"cg:rl:login:lock:{clean_email}:{ip}"
        streak_key = f"cg:rl:login:streak:{clean_email}:{ip}"
        ip_fail_key = f"cg:rl:login:ip_fail:{ip}"

        # 1. Track per-IP failures (20/hour)
        pipe = self._r.pipeline()
        pipe.incr(ip_fail_key)
        pipe.ttl(ip_fail_key)
        ip_count, ip_ttl = pipe.execute()
        if ip_ttl == -1 or ip_ttl == -2:
            self._r.expire(ip_fail_key, 3600)
            ip_ttl = 3600

        # 2. Track per-(email+IP) failures (5 within 15 mins)
        pipe = self._r.pipeline()
        pipe.incr(fail_key)
        pipe.ttl(fail_key)
        count, ttl = pipe.execute()

        if ttl == -1 or ttl == -2:
            self._r.expire(fail_key, 900)  # 15 minutes

        if count >= 5:
            # Trigger lock with exponential backoff: 900s, 1800s, 3600s
            streak = self._r.incr(streak_key)
            self._r.expire(streak_key, 86400)  # Remember streak for 24 hours

            lock_duration = min(3600, 900 * (2 ** (streak - 1)))
            self._r.set(lock_key, "1", ex=lock_duration)
            self._r.delete(fail_key)
            return lock_duration

        if ip_count >= 20:
            return max(1, ip_ttl)

        return None

    def reset_login_failures(self, email: str, ip: str) -> None:
        """Clear login failure counters upon successful login for this email+IP."""
        clean_email = email.strip().lower()
        fail_key = f"cg:rl:login:fail:{clean_email}:{ip}"
        lock_key = f"cg:rl:login:lock:{clean_email}:{ip}"
        streak_key = f"cg:rl:login:streak:{clean_email}:{ip}"
        self._r.delete(fail_key, lock_key, streak_key)
