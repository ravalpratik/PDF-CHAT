"""Integration test: upload a PDF, process it, ask a question, verify grounding.

Requires no external services (uses offline fakes for embeddings and LLM),
but exercises the full real pipeline: PyMuPDF extraction, chunking, ChromaDB
storage, semantic retrieval, prompt construction, and streaming chat.
"""

from __future__ import annotations

import time

from fastapi.testclient import TestClient

from app.dependencies import get_chat_service, get_document_service
from app.main import create_app
from app.rag.chunker import Chunker
from app.rag.pipeline import RAGPipeline
from app.rag.retriever import Retriever
from app.rag.vector_store import VectorStore
from app.services.chat_service import ChatService
from app.services.document_service import DocumentService, DocumentStore
from tests.conftest import FakeEmbeddingProvider, FakeLLMProvider, create_pdf, make_settings


def test_upload_process_chat_verify_sources(tmp_path):
    settings = make_settings(tmp_path)
    store = DocumentStore(settings.metadata_store_path)
    embeddings = FakeEmbeddingProvider()
    vector_store = VectorStore(settings.chroma_dir, embeddings)
    chunker = Chunker(settings.chunk_size, settings.chunk_overlap)
    retriever = Retriever(vector_store, embeddings, settings)
    pipeline = RAGPipeline(settings, chunker, embeddings, vector_store, retriever, FakeLLMProvider())
    document_service = DocumentService(settings, store, pipeline)
    chat_service = ChatService(settings, pipeline)

    app = create_app()
    app.dependency_overrides[get_document_service] = lambda: document_service
    app.dependency_overrides[get_chat_service] = lambda: chat_service

    pdf = create_pdf(
        tmp_path / "transformers.pdf",
        [
            "The attention mechanism allows models to focus on relevant parts of the input.",
            "Transformers use self-attention to capture relationships between all positions.",
        ],
    )

    with TestClient(app) as client:
        with open(pdf, "rb") as handle:
            upload = client.post(
                "/api/documents/upload",
                files={"file": ("transformers.pdf", handle, "application/pdf")},
            )
        assert upload.status_code == 202
        document_id = upload.json()["id"]

        processed = None
        for _ in range(100):
            documents = client.get("/api/documents").json()
            for document in documents:
                if document["id"] == document_id and document["status"] == "processed":
                    processed = document
            if processed:
                break
            time.sleep(0.02)
        assert processed is not None, "document never reached processed status"
        assert processed["page_count"] == 2

        chat = client.post(
            "/api/chat",
            json={
                "document_id": document_id,
                "question": "How do transformers capture relationships between positions?",
                "history": [],
            },
        )
        assert chat.status_code == 200
        body = chat.text

        assert "event: sources" in body
        assert "transformers.pdf" in body
        assert '"page": 2' in body
        assert "test answer" in body

        delete_response = client.delete(f"/api/documents/{document_id}")
        assert delete_response.status_code == 204

        assert vector_store.count() == 0
        assert vector_store.query("transformers", top_k=3) == []