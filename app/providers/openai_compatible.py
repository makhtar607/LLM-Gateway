import httpx

from app.providers.base import Provider
from app.schemas.chat import ChatRequest


class OpenAICompatibleProvider(Provider):
    def __init__(
        self, name: str, base_url: str, api_key: str, model: str, timeout: float = 30.0
    ):
        self.name = name
        self.base_url = base_url
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    async def chat_completion(self, request: ChatRequest) -> dict:
        url = f"{self.base_url}/chat/completions"
        headers = {"Authorization": f"Bearer {self.api_key}"}
        payload = {
            "model": request.model or self.model,
            "messages": [m.model_dump() for m in request.messages],
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            return response.json()
