import asyncio

import httpx
import pytest

from app.core.circuit_breaker import get_breaker, reset_breakers
from app.core.failover import NoProvidersAvailableError, complete_with_failover
from app.providers.base import Provider
from app.schemas.chat import ChatRequest, Message


@pytest.fixture(autouse=True)
def Clear_breakers():
    reset_breakers()
    yield
    reset_breakers()


REQUEST = ChatRequest(messages=[Message(role="user", content="hi")])
ANSWER = {"choices": [{"message": {"role": "assistant", "content": "hello"}}]}


def status_error(code: int) -> httpx.HTTPStatusError:
    req = httpx.Request("GET", "http://test")
    resp = httpx.Response(code, request=req)
    return httpx.HTTPStatusError(f"Status{code}", request=req, response=resp)


class MockProvider(Provider):
    def __init__(self, name, outcomes):
        self.name = name
        self.outcomes = list(outcomes)
        self.calls = 0

    async def chat_completion(self, request):
        self.calls += 1
        outcomes = self.outcomes.pop(0)
        if isinstance(outcomes, Exception):
            raise outcomes
        return outcomes


def run(providers):
    delays = []

    async def fake_sleep(seconds):
        delays.append(seconds)

    result = asyncio.run(complete_with_failover(providers, REQUEST, sleep=fake_sleep))
    return result, delays


def test_first_provider_works():
    gemini = MockProvider("gemini", [ANSWER])

    result, delays = run([gemini])

    assert result == ANSWER
    assert gemini.calls == 1
    assert delays == []


def test_retries_then_succeeds_with_backoff():
    gemini = MockProvider("gemin", [status_error(503), status_error(503), ANSWER])

    result, delays = run([gemini])

    assert result == ANSWER
    assert gemini.calls == 3
    assert delays == [0.5, 1.0]


def test_fails_over_to_next_provider():
    gemini = MockProvider(
        "gemini", [status_error(503), status_error(503), status_error(503)]
    )
    openai = MockProvider("openai", [ANSWER])

    result, delays = run([gemini, openai])

    assert result == ANSWER
    assert delays == [0.5, 1.0]
    assert gemini.calls == 3
    assert openai.calls == 1


def test_no_retry_on_permanent_error():
    gemini = MockProvider("gemini", [status_error(401)])
    openai = MockProvider("openai", [ANSWER])

    result, delays = run([gemini, openai])

    assert delays == []
    assert result == ANSWER
    assert gemini.calls == 1
    assert openai.calls == 1


def test_raises_when_all_providers_fail():
    gemini = MockProvider("gemini", [status_error(404)])
    openai = MockProvider("openai", [status_error(404)])

    with pytest.raises(httpx.HTTPStatusError) as excinfo:
        run([gemini, openai])

    assert excinfo.value.response.status_code == 404


def test_raises_when_all_breakers_open():
    breaker = get_breaker("gemini")
    for _ in range(breaker.failure_threshold):
        breaker.record_failure()

    gemini = MockProvider("gemini", [ANSWER])

    with pytest.raises(NoProvidersAvailableError):
        run([gemini])

    assert gemini.calls == 0
