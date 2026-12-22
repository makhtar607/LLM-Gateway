import httpx

from app.config import Settings
from app.schemas.chat import ChatRequest


async def chat_completion(request: ChatRequest, settings: Settings) -> dict:
    url = f"{settings.gemini_base_url}/chat/completions"
    headers = {"Authorization": f"Bearer {settings.gemini_api_key}"}
    payload = {
        "model": request.model or settings.gemini_model,
        "messages": [m.model_dump() for m in request.messages],
    }
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(url, headers=headers, json=payload)
        response.raise_for_status()
        return response.json()
