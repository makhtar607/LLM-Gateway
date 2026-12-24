import asyncio
import os
import uuid

import pytest
from redis.asyncio import Redis
from redis.exceptions import ConnectionError as RedisConnectionError

from app.core.rate_limiter import RateLimiter

REDIS_URL = os.getenv("TEST_REDIS_URL", "redis://localhost:6379/15")


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def run_with_limiter(test_body):
    async def main():
        redis = Redis.from_url(REDIS_URL)
        try:
            await redis.ping()
        except RedisConnectionError:
            pytest.skip("Redis is not running")
        try:
            clock = FakeClock()
            limiter = RateLimiter(redis, capacity=3, refill_per_second=1.0, clock=clock)
            await test_body(limiter, clock)
        finally:
            await redis.aclose()

    asyncio.run(main())


def new_client() -> str:
    return f"test-{uuid.uuid4()}"


def test_allows_up_to_capacity_then_blocks():
    async def body(limiter, clock):
        client = new_client()
        assert await limiter.allow(client) is True
        assert await limiter.allow(client) is True
        assert await limiter.allow(client) is True
        assert await limiter.allow(client) is False

    run_with_limiter(body)


def test_refills_over_time():
    async def body(limiter, clock):
        client = new_client()
        for _ in range(3):
            await limiter.allow(client)
        assert await limiter.allow(client) is False
        clock.advance(1)
        assert await limiter.allow(client) is True

    run_with_limiter(body)


def test_clients_have_seperate_buckets():
    async def body(limiter, clock):
        a = new_client()
        b = new_client()
        for _ in range(3):
            await limiter.allow(a)
        assert await limiter.allow(a) is False
        assert await limiter.allow(b) is True

    run_with_limiter(body)
