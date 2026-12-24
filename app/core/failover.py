import asyncio
import logging

import httpx

from app.core.circuit_breaker import get_breaker


class NoProvidersAvailableError(Exception):
    """Every provider skipped because each circuit is open"""


RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


def is_retryable(error: Exception) -> bool:
    if isinstance(error, httpx.HTTPStatusError):
        return error.response.status_code in RETRYABLE_STATUS_CODES
    return isinstance(error, httpx.RequestError)


logger = logging.getLogger(__name__)


async def call_with_retry(
    provider,
    request,
    max_retries: int = 3,
    base_delay: float = 0.5,
    sleep=asyncio.sleep,
):
    for attempt in range(1, max_retries + 1):
        try:
            return await provider.chat_completion(request)
        except httpx.HTTPError as error:
            if not is_retryable(error) or attempt == max_retries:
                raise
            delay = base_delay * 2 ** (attempt - 1)
            logger.warning(
                "Provider %s attempt %s failed, retrying in %s",
                provider.name,
                attempt,
                delay,
            )
            await sleep(delay)


async def complete_with_failover(providers, request, sleep=asyncio.sleep):
    last_error = None

    for provider in providers:
        breaker = get_breaker(provider.name)
        if not breaker.allow_request():
            logger.warning("Skipping %s: circuit open", provider.name)
            continue
        try:
            result = await call_with_retry(provider, request, sleep=sleep)
        except httpx.HTTPError as error:
            breaker.record_failure()
            logger.error("Provider %s failed, trying next provider", provider.name)
            last_error = error
            continue
        breaker.record_success()
        return result

    if last_error is None:
        raise NoProvidersAvailableError("All provider circuit breakers are open")
    raise last_error
