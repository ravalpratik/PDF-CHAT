from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from app.config import get_settings
from app.rag.embeddings import EmbeddingError, OllamaEmbeddingProvider
from app.rag.llm import LLMError, OllamaLLMProvider
from app.rag.retriever import Retriever
from app.rag.vector_store import VectorStore


def _source_key(filename: str, page: int) -> str:
    return f"{filename}:{page}"


def load_dataset(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    return data["questions"]


def run_evaluation(dataset_path: Path, document_id: str | None) -> dict:
    settings = get_settings()
    embeddings = OllamaEmbeddingProvider(settings)
    vector_store = VectorStore(settings.chroma_dir, embeddings)
    retriever = Retriever(vector_store, embeddings, settings)
    llm = OllamaLLMProvider(settings)

    questions = load_dataset(dataset_path)

    retrieval_hits = 0
    source_hits = 0
    expected_sources_total = 0
    answer_success = 0
    skipped_llm = False
    results = []

    for item in questions:
        question = item["question"]
        expected = set(item["expected_sources"])
        expected_sources_total += len(expected)

        retrieved = retriever.retrieve(question, document_id)
        retrieved_keys = {_source_key(chunk.filename, chunk.page) for chunk in retrieved}

        hit = bool(expected & retrieved_keys)
        retrieval_hits += int(hit)
        source_hits += len(expected & retrieved_keys)

        answer_ok = False
        if retrieved:
            try:
                messages = [
                    {"role": "system", "content": "Answer using only the context."},
                    {"role": "user", "content": question},
                ]
                tokens = []
                async def _collect():
                    async for token in llm.stream_chat(messages):
                        tokens.append(token)
                import asyncio

                asyncio.run(_collect())
                answer_ok = bool("".join(tokens).strip())
            except (LLMError, EmbeddingError):
                skipped_llm = True
        answer_success += int(answer_ok)

        results.append(
            {
                "question": question,
                "retrieved": sorted(retrieved_keys),
                "expected": sorted(expected),
                "retrieval_hit": hit,
            }
        )

    total = len(questions)
    metrics = {
        "total_questions": total,
        "retrieval_hit_rate": retrieval_hits / total if total else 0.0,
        "source_hit_rate": source_hits / expected_sources_total if expected_sources_total else 0.0,
        "answer_generation_success": answer_success / total if total else 0.0,
        "llm_checked": not skipped_llm,
    }
    return {"metrics": metrics, "results": results}


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate RAG retrieval and generation quality.")
    parser.add_argument(
        "--data",
        type=Path,
        default=Path("evaluation/dataset.json"),
        help="Path to evaluation dataset JSON.",
    )
    parser.add_argument(
        "--document-id",
        type=str,
        default=None,
        help="Restrict retrieval to a single document ID (default: all documents).",
    )
    args = parser.parse_args()

    report = run_evaluation(args.data, args.document_id)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    sys.exit(main())