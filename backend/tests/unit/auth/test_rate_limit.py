"""Unit tests for Redis rate limiting and exponential login lockout."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from clauseguard.auth.rate_limit import RateLimiter


class FakeRedis:
    """Minimal fake Redis client for unit testing rate limit logic."""

    def __init__(self) -> None:
        self.data: dict[str, str] = {}
        self.ttls: dict[str, int] = {}

    def pipeline(self) -> FakeRedisPipeline:
        return FakeRedisPipeline(self)

    def get(self, key: str) -> str | None:
        return self.data.get(key)

    def incr(self, key: str) -> int:
        val = int(self.data.get(key, "0")) + 1
        self.data[key] = str(val)
        return val

    def ttl(self, key: str) -> int:
        if key not in self.data:
            return -2
        return self.ttls.get(key, -1)

    def expire(self, key: str, seconds: int) -> None:
        self.ttls[key] = seconds

    def set(self, key: str, value: str, ex: int | None = None) -> None:
        self.data[key] = value
        if ex:
            self.ttls[key] = ex

    def delete(self, *keys: str) -> int:
        count = 0
        for k in keys:
            if k in self.data:
                del self.data[k]
                self.ttls.pop(k, None)
                count += 1
        return count


class FakeRedisPipeline:

    def __init__(self, fake_redis: FakeRedis) -> None:
        self.r = fake_redis
        self.commands: list[tuple] = []

    def incr(self, key: str) -> FakeRedisPipeline:
        self.commands.append(("incr", key))
        return self

    def ttl(self, key: str) -> FakeRedisPipeline:
        self.commands.append(("ttl", key))
        return self

    def execute(self) -> list:
        res = []
        for cmd, *args in self.commands:
            if cmd == "incr":
                res.append(self.r.incr(args[0]))
            elif cmd == "ttl":
                res.append(self.r.ttl(args[0]))
        return res


@pytest.mark.unit
def test_signup_rate_limiting() -> None:
    fake_r = FakeRedis()
    limiter = RateLimiter(fake_r)  # type: ignore[arg-type]

    ip = "192.168.1.100"
    # First 10 signups pass
    for _ in range(10):
        assert limiter.check_signup(ip) is None

    # 11th signup is blocked
    retry_after = limiter.check_signup(ip)
    assert retry_after is not None
    assert retry_after > 0


@pytest.mark.unit
def test_password_reset_rate_limiting() -> None:
    fake_r = FakeRedis()
    limiter = RateLimiter(fake_r)  # type: ignore[arg-type]

    email = "victim@example.com"
    ip = "192.168.1.101"

    # First 5 requests pass
    for _ in range(5):
        assert limiter.check_password_reset(email, ip) is None

    # 6th request fails
    retry_after = limiter.check_password_reset(email, ip)
    assert retry_after is not None
    assert retry_after > 0


@pytest.mark.unit
def test_login_lockout_exponential_backoff() -> None:
    fake_r = FakeRedis()
    limiter = RateLimiter(fake_r)  # type: ignore[arg-type]

    email = "test@example.com"
    ip = "10.0.0.1"

    # 4 failed logins: no lockout yet
    for _ in range(4):
        lock_sec = limiter.record_login_failure(email, ip)
        assert lock_sec is None
        assert limiter.check_login_lockout(email, ip) is None

    # 5th failed login: lockout triggered with base 900s (15 min)
    lock_sec = limiter.record_login_failure(email, ip)
    assert lock_sec == 900
    assert limiter.check_login_lockout(email, ip) == 900

    # Simulate next streak of 5 failures after lock expires:
    # streak 2 -> 900 * 2 = 1800s
    fake_r.delete(f"cg:rl:login:lock:{email}:{ip}")
    for _ in range(4):
        limiter.record_login_failure(email, ip)
    lock_sec_2 = limiter.record_login_failure(email, ip)
    assert lock_sec_2 == 1800

    # Simulate streak 3 -> 900 * 4 = 3600s (capped at 1 hour)
    fake_r.delete(f"cg:rl:login:lock:{email}:{ip}")
    for _ in range(4):
        limiter.record_login_failure(email, ip)
    lock_sec_3 = limiter.record_login_failure(email, ip)
    assert lock_sec_3 == 3600

    # Successful login clears all failure states
    limiter.reset_login_failures(email, ip)
    assert limiter.check_login_lockout(email, ip) is None


@pytest.mark.unit
def test_different_ip_not_locked_out_of_same_account() -> None:
    fake_r = FakeRedis()
    limiter = RateLimiter(fake_r)  # type: ignore[arg-type]

    email = "target@example.com"
    attacker_ip = "198.51.100.1"
    legitimate_ip = "203.0.113.42"

    # Attacker fails 5 times from attacker_ip -> triggers lockout
    for _ in range(4):
        assert limiter.record_login_failure(email, attacker_ip) is None
    lock_duration = limiter.record_login_failure(email, attacker_ip)
    assert lock_duration == 900

    # Attacker is locked out
    assert limiter.check_login_lockout(email, attacker_ip) is not None

    # Legitimate user from a different IP is NOT locked out
    assert limiter.check_login_lockout(email, legitimate_ip) is None


@pytest.mark.unit
def test_per_ip_limit_20_failed_logins_per_hour() -> None:
    fake_r = FakeRedis()
    limiter = RateLimiter(fake_r)  # type: ignore[arg-type]

    ip = "198.51.100.5"

    # Attacker fails against 19 different accounts (1 failure each) -> under per-(email+ip) limit
    for i in range(19):
        assert limiter.record_login_failure(f"user{i}@example.com", ip) is None
        assert limiter.check_login_lockout(f"user{i}@example.com", ip) is None

    # 20th failure triggers the per-IP rate limit
    retry_after = limiter.record_login_failure("user20@example.com", ip)
    assert retry_after is not None
    assert retry_after > 0

    # Any subsequent check from this IP is blocked
    assert limiter.check_login_lockout("fresh_user@example.com", ip) is not None


@pytest.mark.unit
def test_resend_verification_rate_limiting() -> None:
    fake_r = FakeRedis()
    limiter = RateLimiter(fake_r)  # type: ignore[arg-type]

    email = "user@example.com"
    ip = "192.168.1.50"

    # First 5 requests pass
    for _ in range(5):
        assert limiter.check_resend_verification(email, ip) is None

    # 6th request is blocked by email limit
    retry_after = limiter.check_resend_verification(email, ip)
    assert retry_after is not None
    assert retry_after > 0

    # Check that another email from the same IP is also blocked after 5 requests
    fake_r.delete(f"cg:rl:resend:email:{email}")
    assert limiter.check_resend_verification("other@example.com", ip) is not None
