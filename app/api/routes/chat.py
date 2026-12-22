import logging
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException

from app.config import Settings, get_settings
from app.providers import gemini
from app.schemas.chat import ChatRequest

router = APIRouter()

logger = logging.getLogger(__name__)


@router.post("/chat/completions")
async def chat_completions(
    request: ChatRequest, settings: Annotated[Settings, Depends(get_settings)]
):
    try:
        return await gemini.chat_completion(request, settings)
    except httpx.HTTPStatusError as exc:
        logger.error(
            "provider error: %s, response: %s",
            exc.response.status_code,
            exc.response.text,
        )
        raise HTTPException(
            status_code=502, detail=f"Provider error: {exc.response.status_code}"
        )
    except httpx.RequestError:
        raise HTTPException(status_code=504, detail="Provider unreachable or timed out")
