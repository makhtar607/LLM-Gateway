import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_providers, get_rate_limiter
from app.core.circuit_breaker import reset_breakers
from app.main import app
from app.providers.base import Provider

client = TestClient(app)

BODY = {"messages": [{"role": "user", "content": "Hi"}]}


@pytest.fixture(autouse=True)
def clear_overrides():
    reset_breakers()
    app.dependency_overrides[get_rate_limiter] = lambda: FakeLimiter()
    yield
    app.dependency_overrides.clear()
    reset_breakers()


class FakeProvider(Provider):
    def __init__(
        self,
        name: str = "fake",
        answer: dict | None = None,
        error: Exception | None = None,
    ):
        self.name = name
        self.answer = answer or {}
        self.error = error

    async def chat_completion(self, request) -> dict:
        if self.error:
            raise self.error
        return self.answer


class FakeLimiter:
    def __init__(self, allowed: bool = True):
        self.allowed = allowed
        self.refill_per_second = 0.5

    async def allow(self, client_id: str) -> bool:
        return self.allowed


def use_providers(*providers):
    app.dependency_overrides[get_providers] = lambda: list(providers)


def test_chat_returns_provider_answer():
    answer = {"choices": [{"message": {"role": "assistant", "content": "Hello!"}}]}
    use_providers(FakeProvider(answer=answer))

    response = client.post("/v1/chat/completions", json=BODY)

    assert response.status_code == 200
    assert response.json()["choices"][0]["message"]["content"] == "Hello!"
    app.dependency_overrides.clear()


def test_chat_returns_502_when_provider_errors():
    req = httpx.Request("POST", "https://example.com")
    resp = httpx.Response(503, request=req)
    error = httpx.HTTPStatusError("Service unavailable", request=req, response=resp)
    use_providers(FakeProvider(error=error))

    response = client.post("/v1/chat/completions", json=BODY)

    assert response.status_code == 502
    assert response.json()["detail"] == "Provider error: 503"
    app.dependency_overrides.clear()


def test_chat_returns_504_when_provider_unreachable():
    req = httpx.Request("POST", "https://example.com")
    error = httpx.RequestError("Connection refused", request=req)
    use_providers(FakeProvider(error=error))

    response = client.post("/v1/chat/completions", json=BODY)

    assert response.status_code == 504
    assert response.json()["detail"] == "Provider unreachable or timed out"
    app.dependency_overrides.clear()


def test_user_model_is_ignored():
    answer = {"choices": [{"message": {"role": "assistant", "content": "Hello!"}}]}
    use_providers(FakeProvider(answer=answer))

    body = {"messages": [{"role": "user", "content": "Hi"}], "model": "string"}
    response = client.post("/v1/chat/completions", json=body)

    assert response.status_code == 200


def test_chat_returns_429_when_rate_limited():
    answer = {"choices": [{"message": {"role": "assistant", "content": "Hello!"}}]}
    provider = FakeProvider(answer=answer)
    use_providers(provider)
    app.dependency_overrides[get_rate_limiter] = lambda: FakeLimiter(allowed=False)

    response = client.post("/v1/chat/completions", json=BODY)

    assert response.status_code == 429
    assert response.headers["Retry-After"] == "2"
