from app.config import Settings
from app.providers.base import Provider
from app.providers.openai_compatible import OpenAICompatibleProvider


def build_providers(settings: Settings) -> list[Provider]:
    providers: list[Provider] = []

    if settings.gemini_api_key:
        providers.append(
            OpenAICompatibleProvider(
                name="gemini",
                base_url=settings.gemini_base_url,
                api_key=settings.gemini_api_key,
                model=settings.gemini_model,
            )
        )

    if settings.openrouter_api_key:
        providers.append(
            OpenAICompatibleProvider(
                name="openrouter",
                base_url=settings.openrouter_base_url,
                api_key=settings.openrouter_api_key,
                model=settings.openrouter_model,
            )
        )

    if not providers:
        raise RuntimeError(
            "No providers configured: set GEMINI_API_KEY or OPENROUTER_API_KEY"
        )

    return providers
