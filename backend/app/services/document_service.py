from __future__ import annotations

import asyncio
import json
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

from app.config import Settings
from app.models.schemas import DocumentInfo
from app.rag.pipeline import RAGPipeline
from app.utils.logging import get_logger

logger = get_logger(__name__)

ALLOWED_EXTENSIONS = {".pdf"}


class InvalidFileTypeError(Exception):
    pass


class FileTooLargeError(Exception):
    pass


class EmptyFileError(Exception):
    pass


class DocumentStore:
    """Persists document metadata in a JSON file with atomic writes."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._lock = threading.Lock()
        self._data: dict[str, dict] = {}
        self._load()

    def _load(self) -> None:
        if self.path.exists():
            try:
                self._data = json.loads(self.path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                self._data = {}
        else:
            self._data = {}

    def _persist(self) -> None:
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = self.path.with_suffix(".tmp")
            tmp_path.write_text(
                json.dumps(self._data, indent=2, default=str), encoding="utf-8"
            )
            tmp_path.replace(self.path)

    def create(self, document: dict) -> None:
        self._data[document["id"]] = document
        self._persist()

    def update(self, document_id: str, **fields) -> dict | None:
        document = self._data.get(document_id)
        if document is None:
            return None
        document.update(fields)
        self._persist()
        return document

    def get(self, document_id: str) -> dict | None:
        return self._data.get(document_id)

    def list_all(self) -> list[dict]:
        return list(self._data.values())

    def delete(self, document_id: str) -> bool:
        existed = self._data.pop(document_id, None) is not None
        if existed:
            self._persist()
        return existed


def _sanitize_filename(filename: str) -> str:
    name = Path(filename or "").name
    return name or "document.pdf"


class DocumentService:
    """Business logic for document lifecycle: upload, process, retrieve, delete."""

    def __init__(self, settings: Settings, store: DocumentStore, pipeline: RAGPipeline) -> None:
        self.settings = settings
        self.store = store
        self.pipeline = pipeline
        self._processing_semaphore = asyncio.Semaphore(1)

    def upload(self, filename: str, content: bytes) -> DocumentInfo:
        safe_name = _sanitize_filename(filename)
        if Path(safe_name).suffix.lower() not in ALLOWED_EXTENSIONS:
            raise InvalidFileTypeError("Only PDF files are allowed.")
        if not content:
            raise EmptyFileError("Uploaded file is empty.")
        if len(content) > self.settings.max_upload_size_bytes:
            raise FileTooLargeError(
                f"File exceeds the maximum size of {self.settings.max_upload_size_mb} MB."
            )

        document_id = uuid.uuid4().hex
        self.settings.upload_dir.mkdir(parents=True, exist_ok=True)
        file_path = self.settings.upload_dir / f"{document_id}.pdf"
        file_path.write_bytes(content)

        document = {
            "id": document_id,
            "filename": safe_name,
            "status": "processing",
            "page_count": None,
            "chunk_count": None,
            "error": None,
            "size_bytes": len(content),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self.store.create(document)

        asyncio.get_running_loop().create_task(self._process(document_id))
        logger.info(
            "document queued",
            extra={"ctx_document_id": document_id, "ctx_filename": safe_name},
        )
        return self._to_info(document)

    async def _process(self, document_id: str) -> None:
        async with self._processing_semaphore:
            document = self.store.get(document_id)
            if document is None:
                return
            file_path = self.settings.upload_dir / f"{document_id}.pdf"
            try:
                page_count, chunk_count = await asyncio.to_thread(
                    self.pipeline.ingest, file_path, document_id, document["filename"]
                )
                self.store.update(
                    document_id,
                    status="processed",
                    page_count=page_count,
                    chunk_count=chunk_count,
                    error=None,
                )
                logger.info(
                    "document processed",
                    extra={
                        "ctx_document_id": document_id,
                        "ctx_pages": page_count,
                        "ctx_chunks": chunk_count,
                    },
                )
            except Exception as exc:
                self.store.update(document_id, status="failed", error=str(exc))
                logger.exception(
                    "document processing failed",
                    extra={"ctx_document_id": document_id},
                )

    def get(self, document_id: str) -> DocumentInfo | None:
        document = self.store.get(document_id)
        return self._to_info(document) if document else None

    def list_documents(self) -> list[DocumentInfo]:
        documents = self.store.list_all()
        documents.sort(key=lambda d: d.get("created_at", ""), reverse=True)
        return [self._to_info(document) for document in documents]

    def delete(self, document_id: str) -> bool:
        document = self.store.get(document_id)
        if document is None:
            return False
        self.store.delete(document_id)
        file_path = self.settings.upload_dir / f"{document_id}.pdf"
        if file_path.exists():
            file_path.unlink()
        self.pipeline.vector_store.delete_document(document_id)
        logger.info("document deleted", extra={"ctx_document_id": document_id})
        return True

    @staticmethod
    def _to_info(document: dict) -> DocumentInfo:
        return DocumentInfo(
            id=document["id"],
            filename=document["filename"],
            page_count=document.get("page_count"),
            chunk_count=document.get("chunk_count"),
            status=document["status"],
            error=document.get("error"),
            size_bytes=document.get("size_bytes", 0),
            created_at=datetime.fromisoformat(document["created_at"]),
        )