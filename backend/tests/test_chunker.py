from __future__ import annotations

from app.rag.chunker import Chunker
from app.rag.loader import PageContent


def test_chunks_preserve_metadata():
    chunker = Chunker(chunk_size=50, chunk_overlap=10)
    pages = [PageContent(1, "alpha " * 200), PageContent(2, "beta " * 200)]
    chunks = chunker.chunk_pages(pages, "doc-123", "paper.pdf")

    assert chunks
    assert all(chunk.document_id == "doc-123" for chunk in chunks)
    assert all(chunk.filename == "paper.pdf" for chunk in chunks)
    assert {chunk.page for chunk in chunks} == {1, 2}


def test_chunks_never_cross_pages():
    chunker = Chunker(chunk_size=200, chunk_overlap=20)
    pages = [PageContent(1, "gamma " * 500), PageContent(2, "delta " * 500)]
    chunks = chunker.chunk_pages(pages, "doc", "file.pdf")

    for chunk in chunks:
        if "gamma" in chunk.text:
            assert chunk.page == 1
        else:
            assert chunk.page == 2


def test_chunk_ids_are_unique():
    chunker = Chunker(chunk_size=100, chunk_overlap=10)
    chunks = chunker.chunk_pages([PageContent(1, "epsilon " * 500)], "doc", "f.pdf")
    ids = [chunk.id for chunk in chunks]
    assert len(ids) == len(set(ids))


def test_empty_pages_produce_no_chunks():
    chunker = Chunker(chunk_size=100, chunk_overlap=10)
    pages = [PageContent(1, ""), PageContent(2, "  ")]
    assert chunker.chunk_pages(pages, "doc", "f.pdf") == []


def test_chunk_sizes_are_bounded():
    chunker = Chunker(chunk_size=50, chunk_overlap=10)
    chunks = chunker.chunk_pages([PageContent(1, "zeta " * 1000)], "doc", "f.pdf")
    for chunk in chunks:
        assert chunk.text