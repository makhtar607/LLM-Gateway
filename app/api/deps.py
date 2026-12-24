from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from redis.asyncio import Redis

from app.config import Settings, get_settings
from app.core.rate_limiter import RateLimiter
from app.providers.base import Provider
from app.providers.registry import build_providers


def get_providers(
    settings: Annotated[Settings, Depends(get_settings)],
) -> list[Provider]:
    return build_providers(settings)


@lru_cache
def get_redis() -> Redis:
    return Redis.from_url(get_settings().redis_url)


def get_rate_limiter(
    settings: Annotated[Settings, Depends(get_settings)],
) -> RateLimiter:
    return RateLimiter(
        redis=get_redis(),
        capacity=settings.rate_limit_capacity,
        refill_per_second=settings.rate_limit_refill_per_second,
    )
