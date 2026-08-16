from __future__ import annotations

from app.models.schemas import ChatHistoryMessage
from app.rag.prompts import SYSTEM_PROMPT, build_grounded_prompt, format_context
from app.rag.vector_store import RetrievedChunk


def make_chunk(text: str, page: int) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id="chunk-1",
        text=text,
        document_id="doc-1",
        filename="paper.pdf",
        page=page,
        score=0.9,
    )


def test_system_prompt_grounds_the_model():
    assert "only" in SYSTEM_PROMPT.lower()
    assert "uploaded documents" in SYSTEM_PROMPT.lower()
    assert "couldn't find enough information" in SYSTEM_PROMPT


def test_context_includes_filename_and_page():
    context = [make_chunk("some content", 4)]
    formatted = format_context(context)
    assert "paper.pdf" in formatted
    assert "page 4" in formatted


def test_build_grounded_prompt_includes_history_and_context():
    history = [
        ChatHistoryMessage(role="user", content="What is gradient descent?"),
        ChatHistoryMessage(role="assistant", content="It is an optimization algorithm."),
    ]
    context = [make_chunk("gradient descent details", 7)]
    messages = build_grounded_prompt("What problem does it solve?", context, history)

    assert [message["role"] for message in messages] == ["system", "user", "assistant", "user"]
    last = messages[-1]["content"]
    assert "What problem does it solve?" in last
    assert "paper.pdf" in last
    assert "gradient descent details" in last


def test_empty_context_is_handled():
    messages = build_grounded_prompt("Any question", [], [])
    assert "no context provided" in messages[-1]["content"]