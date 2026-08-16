from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import chromadb

from app.rag.chunker import Chunk
from app.rag.embeddings import EmbeddingProvider
from app.utils.logging import get_logger

logger = get_logger(__name__)

COLLECTION_NAME = "pdf_chunks"


@dataclass
class RetrievedChunk:
    chunk_id: str
    text: str
    document_id: str
    filename: str
    page: int
    score: float


class VectorStore:
    """ChromaDB-backed store of chunk embeddings with document metadata."""

    def __init__(self, persist_dir: Path, embedding_provider: EmbeddingProvider) -> None:
        self._embedding_provider = embedding_provider
        self._client = chromadb.PersistentClient(path=str(persist_dir))
        self._collection = self._client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    def add_chunks(self, chunks: list[Chunk]) -> int:
        if not chunks:
            return 0
        embeddings = self._embedding_provider.embed_documents([c.text for c in chunks])
        ids = [c.id for c in chunks]
        documents = [c.text for c in chunks]
        metadatas = [
            {"document_id": c.document_id, "filename": c.filename, "page": c.page}
            for c in chunks
        ]
        self._collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )
        logger.info("vectors inserted", extra={"ctx_count": len(chunks)})
        return len(chunks)

    def query(
        self,
        query_text: str,
        top_k: int,
        document_id: str | None = None,
    ) -> list[RetrievedChunk]:
        if self._collection.count() == 0:
            return []

        query_embedding = self._embedding_provider.embed_query(query_text)
        where = {"document_id": document_id} if document_id else None
        result = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where,
            include=["documents", "metadatas", "distances"],
        )

        ids = result.get("ids", [[]])[0]
        if not ids:
            return []

        documents = result["documents"][0]
        metadatas = result["metadatas"][0]
        distances = result["distances"][0]

        chunks = [
            RetrievedChunk(
                chunk_id=chunk_id,
                text=documents[idx],
                document_id=metadatas[idx].get("document_id", ""),
                filename=metadatas[idx].get("filename", ""),
                page=int(metadatas[idx].get("page", 0)),
                score=1.0 - float(distances[idx]),
            )
            for idx, chunk_id in enumerate(ids)
        ]
        logger.info(
            "retrieval completed",
            extra={"ctx_query_chars": len(query_text), "ctx_results": len(chunks)},
        )
        return chunks

    def delete_document(self, document_id: str) -> None:
        self._collection.delete(where={"document_id": document_id})
        logger.info("vectors deleted", extra={"ctx_document_id": document_id})

    def count(self) -> int:
        return self._collection.count()