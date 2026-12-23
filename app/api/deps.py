from typing import Annotated

from fastapi import Depends

from app.config import Settings, get_settings
from app.providers.base import Provider
from app.providers.registry import build_providers


def get_providers(
    settings: Annotated[Settings, Depends(get_settings)],
) -> list[Provider]:
    return build_providers(settings)
