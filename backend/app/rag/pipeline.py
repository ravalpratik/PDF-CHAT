from __future__ import annotations

from pathlib import Path
from typing import AsyncGenerator

from app.config import Settings
from app.rag.chunker import Chunker
from app.rag.embeddings import EmbeddingProvider
from app.rag.llm import LLMProvider
from app.rag.loader import extract_pdf
from app.rag.prompts import build_grounded_prompt
from app.rag.retriever import Retriever
from app.rag.vector_store import RetrievedChunk, VectorStore

NO_CONTEXT_ANSWER = (
    "I couldn't find enough information in the uploaded documents to answer that reliably."
)


class RAGPipeline:
    """Orchestrates ingestion, retrieval, and grounded answer generation."""

    def __init__(
        self,
        settings: Settings,
        chunker: Chunker,
        embedding_provider: EmbeddingProvider,
        vector_store: VectorStore,
        retriever: Retriever,
        llm: LLMProvider,
    ) -> None:
        self.settings = settings
        self.chunker = chunker
        self.embeddings = embedding_provider
        self.vector_store = vector_store
        self.retriever = retriever
        self.llm = llm

    def ingest(self, pdf_path: Path, document_id: str, filename: str) -> tuple[int, int]:
        """Extract, chunk, embed, and store a PDF. Returns (page_count, chunk_count)."""
        pages = extract_pdf(pdf_path)
        chunks = self.chunker.chunk_pages(pages, document_id, filename)
        if not chunks:
            raise ValueError("No text chunks could be created from the PDF.")
        self.vector_store.add_chunks(chunks)
        return len(pages), len(chunks)

    def retrieve(self, question: str, document_id: str | None = None) -> list[RetrievedChunk]:
        return self.retriever.retrieve(question, document_id)

    async def stream_answer(
        self,
        question: str,
        history: list,
        document_id: str | None,
    ) -> AsyncGenerator[dict, None]:
        """Yield RAG events: start, sources, token, done."""
        chunks = self.retriever.retrieve(question, document_id)
        yield {
            "type": "start",
            "data": {"document_id": document_id, "question": question},
        }

        sources = [
            {
                "document_id": chunk.document_id,
                "filename": chunk.filename,
                "page": chunk.page,
                "chunk_id": chunk.chunk_id,
                "snippet": chunk.text[:300],
            }
            for chunk in chunks
        ]
        yield {"type": "sources", "data": {"sources": sources}}

        if not chunks:
            yield {"type": "done", "data": {"answer": NO_CONTEXT_ANSWER, "sources": []}}
            return

        messages = build_grounded_prompt(question, chunks, history)
        answer_parts: list[str] = []
        async for token in self.llm.stream_chat(messages):
            answer_parts.append(token)
            yield {"type": "token", "data": {"token": token}}

        answer = "".join(answer_parts)
        yield {"type": "done", "data": {"answer": answer, "sources": sources}}