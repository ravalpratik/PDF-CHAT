from __future__ import annotations

import hashlib
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import fitz
import pytest

from app.config import Settings
from app.rag.chunker import Chunker
from app.rag.embeddings import EmbeddingProvider
from app.rag.pipeline import RAGPipeline
from app.rag.retriever import Retriever
from app.rag.vector_store import VectorStore


def make_fake_ollama() -> str:
    """Start a tiny stub Ollama HTTP server. Returns its base URL."""

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length) or b"{}")
            if self.path == "/api/embed":
                texts = body.get("input", [])
                embeddings = []
                for index, text in enumerate(texts):
                    vector = [0.0] * 8
                    digest = int(hashlib.md5(text.encode()).hexdigest(), 16)
                    vector[digest % 8] = 0.8
                    vector[(digest + 1) % 8] = 0.2
                    embeddings.append(vector)
                payload = json.dumps({"embeddings": embeddings}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
            elif self.path == "/api/chat":
                lines = [
                    json.dumps(
                        {
                            "model": "stub",
                            "message": {"role": "assistant", "content": "Stubbed "},
                            "done": False,
                        }
                    ),
                    json.dumps(
                        {
                            "model": "stub",
                            "message": {"role": "assistant", "content": "answer."},
                            "done": False,
                        }
                    ),
                    json.dumps({"model": "stub", "done": True}),
                ]
                payload = ("\n".join(lines) + "\n").encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/x-ndjson")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
            else:
                self.send_response(404)
                self.end_headers()

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return f"http://127.0.0.1:{server.server_port}"


class FakeEmbeddingProvider:
    """Deterministic offline embeddings based on character bigram hashing."""

    dimensions = 1024

    def _vector(self, text: str) -> list[float]:
        lowered = text.lower()
        vector = [0.0] * self.dimensions
        for index in range(len(lowered) - 1):
            bigram = lowered[index : index + 2]
            digest = int(hashlib.md5(bigram.encode()).hexdigest(), 16)
            vector[digest % self.dimensions] += 1.0
        norm = sum(value * value for value in vector) ** 0.5
        return [value / norm for value in vector] if norm else vector

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._vector(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vector(text)


class FakeLLMProvider:
    async def stream_chat(self, messages: list[dict]):
        for token in ["This ", "is ", "a ", "test ", "answer."]:
            yield token


def make_settings(tmp_path: Path) -> Settings:
    return Settings(
        upload_dir=tmp_path / "uploads",
        chroma_dir=tmp_path / "chroma",
        data_dir=tmp_path / "data",
        metadata_store_path=tmp_path / "data" / "documents.json",
        ollama_base_url="http://ollama:11434",
        ollama_chat_model="fake-chat-model",
        ollama_embed_model="fake-embed-model",
        rag_top_k=3,
        chunk_size=200,
        chunk_overlap=20,
    )


@pytest.fixture
def settings(tmp_path):
    return make_settings(tmp_path)


@pytest.fixture
def embedding_provider():
    return FakeEmbeddingProvider()


@pytest.fixture
def vector_store(settings, embedding_provider):
    return VectorStore(settings.chroma_dir, embedding_provider)


@pytest.fixture
def chunker(settings):
    return Chunker(settings.chunk_size, settings.chunk_overlap)


@pytest.fixture
def pipeline(settings, embedding_provider, vector_store):
    chunker = Chunker(settings.chunk_size, settings.chunk_overlap)
    retriever = Retriever(vector_store, embedding_provider, settings)
    llm = FakeLLMProvider()
    return RAGPipeline(settings, chunker, embedding_provider, vector_store, retriever, llm)


def create_pdf(path: Path, pages: list[str]) -> Path:
    document = fitz.open()
    for text in pages:
        page = document.new_page()
        page.insert_text((72, 72), text)
    document.save(str(path))
    document.close()
    return path