from __future__ import annotations

import json
from typing import AsyncGenerator, Protocol

import httpx

from app.config import Settings
from app.utils.logging import get_logger

logger = get_logger(__name__)


class LLMError(Exception):
    """Raised when the LLM cannot generate a response."""


class LLMProvider(Protocol):
    async def stream_chat(self, messages: list[dict]) -> AsyncGenerator[str, None]: ...


class OllamaLLMProvider:
    """Streams chat completions from a local Ollama server."""

    def __init__(self, settings: Settings) -> None:
        self.base_url = settings.ollama_base_url.rstrip("/")
        self.model = settings.ollama_chat_model

    async def stream_chat(self, messages: list[dict]) -> AsyncGenerator[str, None]:
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": True,
            "options": {"temperature": 0.2},
        }
        logger.info(
            "llm request started",
            extra={"ctx_model": self.model, "ctx_messages": len(messages)},
        )
        try:
            async with httpx.AsyncClient(timeout=None) as client:
                async with client.stream(
                    "POST", f"{self.base_url}/api/chat", json=payload
                ) as response:
                    if response.status_code != 200:
                        raise LLMError(
                            f"Ollama chat request failed (status {response.status_code}). "
                            f"Is the chat model '{self.model}' pulled?"
                        )
                    async for line in response.aiter_lines():
                        if not line.strip():
                            continue
                        try:
                            data = json.loads(line)
                        except json.JSONDecodeError:
                            continue
                        if data.get("done"):
                            break
                        delta = data.get("message", {}).get("content", "")
                        if delta:
                            yield delta
        except httpx.HTTPError as exc:
            raise LLMError("Could not reach Ollama chat service. Is Ollama running?") from exc