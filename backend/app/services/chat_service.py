from __future__ import annotations

import json
from typing import AsyncGenerator

from app.config import Settings
from app.models.schemas import ChatHistoryMessage
from app.rag.pipeline import RAGPipeline
from app.utils.logging import get_logger

logger = get_logger(__name__)


class ChatService:
    """Orchestrates chat: trims history, runs the pipeline, formats SSE events."""

    def __init__(self, settings: Settings, pipeline: RAGPipeline) -> None:
        self.settings = settings
        self.pipeline = pipeline

    async def stream_events(
        self,
        question: str,
        history: list[ChatHistoryMessage],
        document_id: str | None,
    ) -> AsyncGenerator[str, None]:
        limited_history = history[-self.settings.max_history_messages :]
        try:
            async for event in self.pipeline.stream_answer(question, limited_history, document_id):
                yield self._format_sse(event)
        except Exception as exc:
            logger.exception("chat streaming failed")
            yield self._format_sse(
                {
                    "type": "error",
                    "data": {"message": f"Could not generate an answer: {exc}"},
                }
            )

    @staticmethod
    def _format_sse(event: dict) -> str:
        return f"event: {event['type']}\ndata: {json.dumps(event['data'])}\n\n"