from __future__ import annotations

import uuid
from dataclasses import dataclass

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.rag.loader import PageContent


@dataclass
class Chunk:
    id: str
    text: str
    document_id: str
    filename: str
    page: int


def estimate_tokens(text: str) -> int:
    """Rough token estimation (~4 characters per token). Used for split sizing."""
    return max(1, len(text) // 4)


class Chunker:
    def __init__(self, chunk_size: int = 800, chunk_overlap: int = 100) -> None:
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=estimate_tokens,
            separators=["\n\n", "\n", ". ", " ", ""],
        )

    def chunk_pages(
        self,
        pages: list[PageContent],
        document_id: str,
        filename: str,
    ) -> list[Chunk]:
        """Split page text into chunks. Each chunk belongs to exactly one page."""
        chunks: list[Chunk] = []
        for page in pages:
            text = page.text.strip()
            if not text:
                continue
            pieces = self._splitter.split_text(text)
            for piece in pieces:
                piece = piece.strip()
                if not piece:
                    continue
                chunks.append(
                    Chunk(
                        id=uuid.uuid4().hex,
                        text=piece,
                        document_id=document_id,
                        filename=filename,
                        page=page.page_number,
                    )
                )
        return chunks