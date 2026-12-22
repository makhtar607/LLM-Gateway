import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.main import app
from app.providers import gemini

client = TestClient(app)

BODY = {"messages": [{"role": "user", "content": "Hi"}]}


@pytest.fixture(autouse=True)
def fake_settings():
    app.dependency_overrides[get_settings] = lambda: Settings(gemini_api_key="test-key")
    yield
    app.dependency_overrides.clear()


def test_chat_returns_provider_answer(monkeypatch):
    async def fake_chat_completion(request, settings):
        return {"choices": [{"message": {"role": "assistant", "content": "Hello!"}}]}

    monkeypatch.setattr(gemini, "chat_completion", fake_chat_completion)

    response = client.post("/v1/chat/completions", json=BODY)

    assert response.status_code == 200
    assert response.json()["choices"][0]["message"]["content"] == "Hello!"


def test_chat_returns_502_when_provider_errors(monkeypatch):
    async def fake_chat_completion(request, settings):
        req = httpx.Request("POST", "https://example.com")
        resp = httpx.Response(503, request=req)
        raise httpx.HTTPStatusError("Service unavailable", request=req, response=resp)

    monkeypatch.setattr(gemini, "chat_completion", fake_chat_completion)

    response = client.post("/v1/chat/completions", json=BODY)

    assert response.status_code == 502
    assert response.json()["detail"] == "Provider error: 503"
