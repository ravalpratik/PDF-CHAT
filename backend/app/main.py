from __future__ import annotations

from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import chat, documents
from app.config import Settings, get_settings
from app.models.schemas import HealthResponse
from app.utils.logging import get_logger

logger = get_logger(__name__)


def create_app() -> FastAPI:
    settings = get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        settings.upload_dir.mkdir(parents=True, exist_ok=True)
        settings.chroma_dir.mkdir(parents=True, exist_ok=True)
        settings.data_dir.mkdir(parents=True, exist_ok=True)
        logger.info("pdf chat api started", extra={"ctx_ollama": settings.ollama_base_url})
        yield
        logger.info("pdf chat api stopped")

    app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(documents.router, prefix=settings.api_prefix)
    app.include_router(chat.router, prefix=settings.api_prefix)

    @app.get(f"{settings.api_prefix}/health", response_model=HealthResponse)
    async def health() -> HealthResponse:
        ollama_status = "unknown"
        models: list[str] = []
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                response = await client.get(f"{settings.ollama_base_url}/api/tags")
                if response.status_code == 200:
                    ollama_status = "ok"
                    models = [model["name"] for model in response.json().get("models", [])]
                else:
                    ollama_status = "unreachable"
        except httpx.HTTPError:
            ollama_status = "unreachable"
        return HealthResponse(
            status="ok",
            app=settings.app_name,
            ollama={"status": ollama_status, "models": models},
            chat_model_configured=settings.ollama_chat_model,
            embed_model_configured=settings.ollama_embed_model,
        )

    return app


app = create_app()