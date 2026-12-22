from fastapi import FastAPI

from app.api.routes import chat, health

app = FastAPI(title="LLM Gateway", version="1.0.0")

app.include_router(health.router, tags=["Health"])
app.include_router(chat.router, prefix="/v1", tags=["Chat"])
