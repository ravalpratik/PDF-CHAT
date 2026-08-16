from __future__ import annotations

import time

import pytest
from fastapi.testclient import TestClient

from app.dependencies import get_chat_service, get_document_service
from app.main import create_app
from app.rag.chunker import Chunker
from app.rag.pipeline import RAGPipeline
from app.rag.retriever import Retriever
from app.rag.vector_store import VectorStore
from app.services.chat_service import ChatService
from app.services.document_service import DocumentService, DocumentStore
from tests.conftest import FakeEmbeddingProvider, FakeLLMProvider, make_settings


def build_services(tmp_path, max_upload_size_mb: int = 50):
    settings = make_settings(tmp_path)
    settings.max_upload_size_mb = max_upload_size_mb
    store = DocumentStore(settings.metadata_store_path)
    embeddings = FakeEmbeddingProvider()
    vector_store = VectorStore(settings.chroma_dir, embeddings)
    chunker = Chunker(settings.chunk_size, settings.chunk_overlap)
    retriever = Retriever(vector_store, embeddings, settings)
    pipeline = RAGPipeline(settings, chunker, embeddings, vector_store, retriever, FakeLLMProvider())
    document_service = DocumentService(settings, store, pipeline)
    chat_service = ChatService(settings, pipeline)
    return document_service, chat_service


@pytest.fixture
def client(tmp_path):
    document_service, chat_service = build_services(tmp_path)
    app = create_app()
    app.dependency_overrides[get_document_service] = lambda: document_service
    app.dependency_overrides[get_chat_service] = lambda: chat_service
    with TestClient(app) as test_client:
        yield test_client


def wait_until_processed(client, document_id, attempts=100):
    for _ in range(attempts):
        response = client.get("/api/documents")
        for document in response.json():
            if document["id"] == document_id and document["status"] != "processing":
                return document
        time.sleep(0.02)
    raise AssertionError("document never finished processing")


def test_upload_rejects_non_pdf(client):
    response = client.post(
        "/api/documents/upload",
        files={"file": ("notes.txt", b"not a pdf", "text/plain")},
    )
    assert response.status_code == 400


def test_upload_rejects_oversized_file(tmp_path):
    document_service, chat_service = build_services(tmp_path, max_upload_size_mb=1)
    app = create_app()
    app.dependency_overrides[get_document_service] = lambda: document_service
    app.dependency_overrides[get_chat_service] = lambda: chat_service
    with TestClient(app) as test_client:
        response = test_client.post(
            "/api/documents/upload",
            files={"file": ("big.pdf", b"x" * (2 * 1024 * 1024), "application/pdf")},
        )
    assert response.status_code == 413


def test_upload_rejects_empty_file(client):
    response = client.post(
        "/api/documents/upload",
        files={"file": ("empty.pdf", b"", "application/pdf")},
    )
    assert response.status_code == 400


def test_full_document_lifecycle(client, tmp_path):
    from tests.conftest import create_pdf

    pdf = create_pdf(tmp_path / "lifecycle.pdf", ["Lifecycle document content here."])
    with open(pdf, "rb") as handle:
        response = client.post(
            "/api/documents/upload",
            files={"file": ("lifecycle.pdf", handle, "application/pdf")},
        )
    assert response.status_code == 202
    document_id = response.json()["id"]
    assert response.json()["status"] == "processing"

    processed = wait_until_processed(client, document_id)
    assert processed["status"] == "processed"
    assert processed["page_count"] == 1
    assert processed["chunk_count"] >= 1

    listed = client.get("/api/documents").json()
    assert any(document["id"] == document_id for document in listed)

    single = client.get(f"/api/documents/{document_id}")
    assert single.status_code == 200
    assert single.json()["filename"] == "lifecycle.pdf"

    deleted = client.delete(f"/api/documents/{document_id}")
    assert deleted.status_code == 204
    assert client.get(f"/api/documents/{document_id}").status_code == 404


def test_get_missing_document_returns_404(client):
    assert client.get("/api/documents/missing-id").status_code == 404


def test_chat_rejects_empty_question(client):
    response = client.post("/api/chat", json={"question": "   "})
    assert response.status_code == 422


def test_chat_streams_answer_with_sources(client, tmp_path):
    from tests.conftest import create_pdf

    pdf = create_pdf(tmp_path / "stream.pdf", ["The attention mechanism allows models to focus on relevant parts."])
    with open(pdf, "rb") as handle:
        response = client.post(
            "/api/documents/upload",
            files={"file": ("stream.pdf", handle, "application/pdf")},
        )
    document_id = response.json()["id"]
    wait_until_processed(client, document_id)

    response = client.post(
        "/api/chat",
        json={"document_id": document_id, "question": "What is the attention mechanism?"},
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    body = response.text
    assert "event: sources" in body
    assert "stream.pdf" in body
    assert "page" in body
    assert "test answer" in body


def test_real_dependency_wiring(tmp_path, monkeypatch):
    """Exercises the real DI wiring (no overrides) end to end against a stub Ollama."""
    from app.config import Settings
    from tests.conftest import make_fake_ollama

    stub_url = make_fake_ollama()
    settings = make_settings(tmp_path)
    settings.ollama_base_url = stub_url
    settings.ollama_chat_model = "stub"
    settings.ollama_embed_model = "stub"

    import app.dependencies as dependencies

    monkeypatch.setattr(dependencies, "get_settings", lambda: settings)
    dependencies.get_document_service.cache_clear()
    dependencies.get_chat_service.cache_clear()
    dependencies._pipeline = None

    app = create_app()
    with TestClient(app) as test_client:
        from tests.conftest import create_pdf

        pdf = create_pdf(tmp_path / "wired.pdf", ["Wired dependency wiring works."])
        with open(pdf, "rb") as handle:
            response = test_client.post(
                "/api/documents/upload",
                files={"file": ("wired.pdf", handle, "application/pdf")},
            )
        assert response.status_code == 202
        document_id = response.json()["id"]
        processed = wait_until_processed(test_client, document_id)
        assert processed["status"] == "processed"
        assert processed["page_count"] == 1

        health = test_client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"