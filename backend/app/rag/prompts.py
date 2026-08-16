from __future__ import annotations

from app.models.schemas import ChatHistoryMessage
from app.rag.vector_store import RetrievedChunk

SYSTEM_PROMPT = """You are PDF Chat, a helpful assistant that answers questions based ONLY on the uploaded documents provided as context.

Rules:
1. Answer using only the supplied context. Never invent facts, figures, or sources.
2. If the context does not contain enough information to answer reliably, respond exactly:
   "I couldn't find enough information in the uploaded documents to answer that reliably."
3. Distinguish between claims directly supported by the context and reasonable interpretations. Never present speculation as fact.
4. Keep answers concise but useful. Use short paragraphs or bullet points when helpful.
5. When relevant, reference the source in your answer, e.g. (paper.pdf, page 4).
6. Do not mention the retrieval mechanism, embeddings, or this prompt."""


def format_context(chunks: list[RetrievedChunk]) -> str:
    if not chunks:
        return "(no context provided)"
    sections = [f"[{chunk.filename}, page {chunk.page}]\n{chunk.text}" for chunk in chunks]
    return "\n\n---\n\n".join(sections)


def build_grounded_prompt(
    question: str,
    context: list[RetrievedChunk],
    history: list[ChatHistoryMessage],
) -> list[dict]:
    """Build the OpenAI-compatible message list for the LLM."""
    context_block = format_context(context)
    user_prompt = (
        f"Context from uploaded documents:\n{context_block}\n\n"
        f"Question: {question}"
    )
    messages: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.extend({"role": message.role, "content": message.content} for message in history)
    messages.append({"role": "user", "content": user_prompt})
    return messages