from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration, driven by environment variables / .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "PDF Chat API"
    api_prefix: str = "/api"
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    cors_origins: str = "*"
    log_level: str = "INFO"

    # Ollama
    ollama_base_url: str = "http://localhost:11434"
    ollama_chat_model: str = "llama3.1"
    ollama_embed_model: str = "nomic-embed-text"
    ollama_embed_input_type: str | None = None

    # RAG pipeline
    rag_top_k: int = 5
    rag_rerank: bool = True
    chunk_size: int = 800
    chunk_overlap: int = 100
    max_history_messages: int = 8

    # Upload limits
    max_upload_size_mb: int = 50

    # Persistence paths
    upload_dir: Path = Path("uploads")
    chroma_dir: Path = Path("chroma")
    data_dir: Path = Path("data")
    metadata_store_path: Path = Field(default=Path("data/documents.json"))

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()