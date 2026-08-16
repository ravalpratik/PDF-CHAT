from __future__ import annotations

from typing import Protocol

import httpx

from app.config import Settings
from app.utils.logging import get_logger

logger = get_logger(__name__)


class EmbeddingError(Exception):
    """Raised when embedding generation fails."""


class EmbeddingProvider(Protocol):
    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class OllamaEmbeddingProvider:
    """Embeds documents and queries using an Ollama embedding model."""

    def __init__(self, settings: Settings) -> None:
        self.base_url = settings.ollama_base_url.rstrip("/")
        self.model = settings.ollama_embed_model
        self.input_type = settings.ollama_embed_input_type
        self._client = httpx.Client(timeout=120)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        payload: dict = {"model": self.model, "input": texts}
        if self.input_type:
            payload["input_type"] = self.input_type
        embeddings = self._call(payload)
        logger.info(
            "embeddings generated",
            extra={"ctx_model": self.model, "ctx_count": len(embeddings)},
        )
        return embeddings

    def embed_query(self, text: str) -> list[float]:
        payload: dict = {"model": self.model, "input": [text]}
        if self.input_type:
            payload["input_type"] = "search_query"
        embeddings = self._call(payload)
        return embeddings[0]

    def _call(self, payload: dict) -> list[list[float]]:
        try:
            response = self._client.post(f"{self.base_url}/api/embed", json=payload)
            response.raise_for_status()
            data = response.json()
        except httpx.HTTPStatusError as exc:
            raise EmbeddingError(
                f"Ollama embedding request failed (status {exc.response.status_code}). "
                f"Is the embedding model '{self.model}' pulled?"
            ) from exc
        except httpx.HTTPError as exc:
            raise EmbeddingError("Could not reach Ollama for embeddings. Is Ollama running?") from exc
        return data["embeddings"]