class TestMemoryRateLimiter:
    def test_allows_within_limit(self):
        from app.core.security import MemoryRateLimiter

        limiter = MemoryRateLimiter(max_requests=5, window_seconds=60)
        for _ in range(5):
            assert not limiter.is_rate_limited("test-key")

    def test_blocks_exceeding_limit(self):
        from app.core.security import MemoryRateLimiter

        limiter = MemoryRateLimiter(max_requests=3, window_seconds=60)
        for _ in range(3):
            assert not limiter.is_rate_limited("test-key-block")
        assert limiter.is_rate_limited("test-key-block")

    def test_independent_keys(self):
        from app.core.security import MemoryRateLimiter

        limiter = MemoryRateLimiter(max_requests=2, window_seconds=60)
        limiter.is_rate_limited("key-a")
        limiter.is_rate_limited("key-a")
        assert not limiter.is_rate_limited("key-b")
        assert limiter.is_rate_limited("key-a")
        assert not limiter.is_rate_limited("key-b")

    def test_window_resets(self):
        from app.core.security import MemoryRateLimiter
        import time

        limiter = MemoryRateLimiter(max_requests=2, window_seconds=1)
        limiter.is_rate_limited("reset-key")
        limiter.is_rate_limited("reset-key")
        assert limiter.is_rate_limited("reset-key")
        time.sleep(1.1)
        assert not limiter.is_rate_limited("reset-key")

    def test_redis_limiter_import(self):
        from app.core.security import RedisRateLimiter

        assert RedisRateLimiter is not None



class FakeRedisClient:
    def __init__(self, result=0, error=None):
        self.result = result
        self.error = error
        self.eval_call = None
        self.ping_calls = 0

    def eval(self, *args):
        self.eval_call = args
        if self.error:
            raise self.error
        return self.result

    def ping(self):
        self.ping_calls += 1
        if self.error:
            raise self.error
        return True


def test_redis_rate_limiter_uses_atomic_script_and_hashed_client_key():
    from app.core.security import RedisRateLimiter

    fake = FakeRedisClient(result=1)
    limiter = RedisRateLimiter(
        max_requests=4,
        window_seconds=60,
        redis_client=fake,
    )

    assert limiter.is_rate_limited("192.0.2.15") is True
    assert fake.eval_call is not None
    script, key_count, redis_key, window_ms, maximum, member = fake.eval_call
    assert key_count == 1
    assert script == RedisRateLimiter._SCRIPT
    assert "redis.call('TIME')" in script
    assert redis_key.startswith("bls:api-rate-limit:")
    assert "192.0.2.15" not in redis_key
    assert int(window_ms) == 60_000
    assert int(maximum) == 4
    assert len(member) == 32


def test_redis_rate_limiter_fails_closed_when_store_is_unavailable():
    import pytest

    from app.core.security import RateLimitBackendUnavailable, RedisRateLimiter

    limiter = RedisRateLimiter(
        max_requests=4,
        window_seconds=60,
        redis_client=FakeRedisClient(error=OSError("connection down")),
    )

    with pytest.raises(RateLimitBackendUnavailable):
        limiter.is_rate_limited("192.0.2.15")


def test_redis_rate_limiter_ping_checks_store_health():
    from app.core.security import RedisRateLimiter

    fake = FakeRedisClient()
    limiter = RedisRateLimiter(redis_client=fake)
    limiter.ping()
    assert fake.ping_calls == 1
