import logging
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_providers
from app.providers.base import Provider
from app.schemas.chat import ChatRequest

router = APIRouter()

logger = logging.getLogger(__name__)


@router.post("/chat/completions")
async def chat_completions(
    request: ChatRequest, providers: Annotated[list[Provider], Depends(get_providers)]
):
    provider = providers[0]  # For now, just use the first provider
    try:
        return await provider.chat_completion(request)
    except httpx.HTTPStatusError as exc:
        logger.error(
            "Provider %s failed (%s %s): %s",
            provider.name,
            exc.response.status_code,
            exc.response.url,
            exc.response.text,
        )
        raise HTTPException(
            status_code=502, detail=f"Provider error: {exc.response.status_code}"
        )
    except httpx.RequestError as exc:
        logger.error(
            "Provider %s unreachable or timed out: %s",
            provider.name,
            exc,
        )
        raise HTTPException(status_code=504, detail="Provider unreachable or timed out")
