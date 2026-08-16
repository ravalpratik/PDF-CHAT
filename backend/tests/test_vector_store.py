from __future__ import annotations

from app.rag.loader import PageContent


def test_add_and_query_chunks(settings, vector_store, chunker):
    pages = [PageContent(1, "The quick brown fox jumps over the lazy dog.")]
    chunks = chunker.chunk_pages(pages, "doc-a", "a.pdf")
    vector_store.add_chunks(chunks)

    results = vector_store.query("quick brown fox", top_k=3, document_id="doc-a")
    assert results
    assert results[0].document_id == "doc-a"
    assert results[0].page == 1
    assert "fox" in results[0].text


def test_query_filters_by_document(settings, vector_store, chunker):
    doc_a = chunker.chunk_pages([PageContent(1, "apples grow on trees in orchards")], "doc-a", "a.pdf")
    doc_b = chunker.chunk_pages([PageContent(1, "rockets fly to space quickly")], "doc-b", "b.pdf")
    vector_store.add_chunks(doc_a + doc_b)

    results = vector_store.query("apples", top_k=5, document_id="doc-a")
    assert results
    assert all(result.document_id == "doc-a" for result in results)


def test_delete_document_removes_vectors(settings, vector_store, chunker):
    chunks = chunker.chunk_pages([PageContent(1, "deletable content here")], "doc-x", "x.pdf")
    vector_store.add_chunks(chunks)
    assert vector_store.query("deletable content", top_k=3)

    vector_store.delete_document("doc-x")
    assert vector_store.query("deletable content", top_k=3) == []
    assert vector_store.count() == 0


def test_metadata_preserved_on_retrieval(settings, vector_store, chunker):
    chunks = chunker.chunk_pages([PageContent(3, "unique marker text zebra")], "doc-9", "report.pdf")
    vector_store.add_chunks(chunks)

    results = vector_store.query("zebra", top_k=1, document_id="doc-9")
    assert len(results) == 1
    assert results[0].chunk_id == chunks[0].id
    assert results[0].filename == "report.pdf"
    assert results[0].page == 3