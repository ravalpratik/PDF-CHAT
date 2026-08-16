from __future__ import annotations

from functools import lru_cache

from app.config import Settings, get_settings
from app.rag.chunker import Chunker
from app.rag.embeddings import OllamaEmbeddingProvider
from app.rag.llm import OllamaLLMProvider
from app.rag.pipeline import RAGPipeline
from app.rag.retriever import Retriever
from app.rag.vector_store import VectorStore
from app.services.chat_service import ChatService
from app.services.document_service import DocumentService, DocumentStore


def _build_pipeline(settings: Settings) -> RAGPipeline:
    embeddings = OllamaEmbeddingProvider(settings)
    vector_store = VectorStore(settings.chroma_dir, embeddings)
    chunker = Chunker(settings.chunk_size, settings.chunk_overlap)
    retriever = Retriever(vector_store, embeddings, settings)
    llm = OllamaLLMProvider(settings)
    return RAGPipeline(settings, chunker, embeddings, vector_store, retriever, llm)


_pipeline: RAGPipeline | None = None


def _get_pipeline() -> RAGPipeline:
    """Build the pipeline once and reuse it across services."""
    global _pipeline
    if _pipeline is None:
        _pipeline = _build_pipeline(get_settings())
    return _pipeline


@lru_cache
def get_document_service() -> DocumentService:
    settings = get_settings()
    store = DocumentStore(settings.metadata_store_path)
    return DocumentService(settings, store, _get_pipeline())


@lru_cache
def get_chat_service() -> ChatService:
    return ChatService(get_settings(), _get_pipeline())