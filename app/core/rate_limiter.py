import time
from collections.abc import Callable
from typing import Any, cast

from redis.asyncio import Redis
from redis.commands.core import AsyncScript

TOKEN_BUCKET_LUA = """
local key = KEYS[1]
local capacity = tonumber(ARGV[1])
local refill_per_second = tonumber(ARGV[2])
local now = tonumber(ARGV[3])

local bucket = redis.call("HMGET", key, "tokens", "updated_at")
local tokens = tonumber(bucket[1]) or capacity
local updated_at = tonumber(bucket[2]) or now

local elapsed = math.max(0, now - updated_at)
tokens = math.min(capacity, tokens + elapsed * refill_per_second)

local allowed = 0
if tokens >= 1 then
    tokens = tokens - 1
    allowed = 1
end

redis.call("HSET", key, "tokens", tokens, "updated_at", now)
redis.call("EXPIRE", key, math.ceil(capacity / refill_per_second) * 2)

return {allowed, tostring(tokens)}
"""


class RateLimiter:
    def __init__(
        self,
        redis: Redis,
        capacity: int,
        refill_per_second: float,
        clock: Callable[[], float] = time.time,
    ):
        self.redis = redis
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self.clock = clock
        self.script: AsyncScript = redis.register_script(TOKEN_BUCKET_LUA)

    async def allow(self, client_id: str) -> bool:
        key = f"ratelimit:{client_id}"
        result = await self.script(
            keys=[key],
            args=[self.capacity, self.refill_per_second, self.clock()],
        )
        allowed, _tokens = cast(list[Any], result)
        return allowed == 1
