from abc import ABC, abstractmethod

from app.schemas.chat import ChatRequest


class Provider(ABC):
    name: str

    @abstractmethod
    async def chat_completion(self, request: ChatRequest) -> dict: ...
