from __future__ import annotations

import re

from app.config import Settings
from app.rag.embeddings import EmbeddingProvider
from app.rag.vector_store import RetrievedChunk, VectorStore

_WORD_RE = re.compile(r"[a-z0-9']+", re.IGNORECASE)


def _tokenize(text: str) -> set[str]:
    return set(_WORD_RE.findall(text.lower()))


class Retriever:
    """Retrieves relevant chunks and optionally re-ranks them by lexical overlap."""

    def __init__(
        self,
        vector_store: VectorStore,
        embedding_provider: EmbeddingProvider,
        settings: Settings,
    ) -> None:
        self._vector_store = vector_store
        self._embeddings = embedding_provider
        self._settings = settings

    def retrieve(
        self,
        question: str,
        document_id: str | None = None,
    ) -> list[RetrievedChunk]:
        candidates = self._vector_store.query(
            question,
            top_k=self._settings.rag_top_k * 2,
            document_id=document_id,
        )
        if self._settings.rag_rerank and candidates:
            candidates = self._rerank(question, candidates)
        return candidates[: self._settings.rag_top_k]

    def _rerank(self, question: str, chunks: list[RetrievedChunk]) -> list[RetrievedChunk]:
        query_tokens = _tokenize(question)
        if not query_tokens:
            return chunks
        for chunk in chunks:
            document_tokens = _tokenize(chunk.text)
            overlap = len(query_tokens & document_tokens) / len(query_tokens)
            chunk.score = 0.6 * chunk.score + 0.4 * overlap
        chunks.sort(key=lambda c: c.score, reverse=True)
        return chunks