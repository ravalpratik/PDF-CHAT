from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

MAX_QUESTION_LENGTH = 2000
MAX_MESSAGE_LENGTH = 8000


class SourceCitation(BaseModel):
    """A single source reference attached to an answer."""

    model_config = ConfigDict(extra="ignore")

    document_id: str
    filename: str
    page: int
    chunk_id: str
    snippet: str = ""


class ChatHistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=MAX_MESSAGE_LENGTH)


class DocumentInfo(BaseModel):
    id: str
    filename: str
    page_count: int | None = None
    chunk_count: int | None = None
    status: Literal["processing", "processed", "failed"]
    error: str | None = None
    size_bytes: int
    created_at: datetime


class ChatRequest(BaseModel):
    document_id: str | None = None
    question: str
    history: list[ChatHistoryMessage] = Field(default_factory=list)

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("question must not be empty")
        if len(value) > MAX_QUESTION_LENGTH:
            raise ValueError(f"question must be at most {MAX_QUESTION_LENGTH} characters")
        return value


class HealthResponse(BaseModel):
    status: str
    app: str
    ollama: dict
    chat_model_configured: str
    embed_model_configured: str