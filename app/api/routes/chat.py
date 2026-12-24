import logging
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_providers
from app.core.failover import NoProvidersAvailableError, complete_with_failover
from app.providers.base import Provider
from app.schemas.chat import ChatRequest

router = APIRouter()

logger = logging.getLogger(__name__)


@router.post("/chat/completions")
async def chat_completions(
    request: ChatRequest, providers: Annotated[list[Provider], Depends(get_providers)]
):
    try:
        return await complete_with_failover(providers, request)
    except httpx.HTTPStatusError as exc:
        logger.error(
            "Provider failed (%s, %s): %s",
            exc.response.status_code,
            exc.response.url,
            exc.response.text,
        )
        raise HTTPException(
            status_code=502, detail=f"Provider error: {exc.response.status_code}"
        )
    except httpx.RequestError as exc:
        logger.error(
            "Provider unreachable or timed out: %s",
            exc,
        )
        raise HTTPException(status_code=504, detail="Provider unreachable or timed out")
    except NoProvidersAvailableError:
        logger.warning("All providers skipped: circuit breakers open")
        raise HTTPException(status_code=503, detail="All providers temporarily down")
