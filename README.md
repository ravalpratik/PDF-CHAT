# PDF Chat

A production-quality **local RAG application** that lets you upload PDF documents, index them into a vector database, and chat with them — with answers **grounded in the uploaded documents** and **page-level citations**.

Everything runs locally via **Ollama** — no paid cloud LLM APIs. Uses FastAPI + ChromaDB + PyMuPDF on the backend and Next.js + React + Tailwind on the frontend.

---

## Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [How RAG works here](#how-rag-works-here)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
  - [Local development](#local-development)
  - [Docker](#docker)
- [Ollama & model setup](#ollama--model-setup)
- [API endpoints](#api-endpoints)
- [Environment variables](#environment-variables)
- [Project structure](#project-structure)
- [How ingestion works](#how-ingestion-works)
- [How retrieval works](#how-retrieval-works)
- [How citations work](#how-citations-work)
- [Tests](#tests)
- [RAG evaluation](#rag-evaluation)
- [Troubleshooting](#troubleshooting)
- [Future improvements](#future-improvements)

---

## Features

- Upload one or more PDF files (drag-and-drop)
- Extract text with page numbers via PyMuPDF
- Configurable chunking (size + overlap)
- Ollama embeddings (`/api/embed`)
- ChromaDB vector storage (persisted locally, cosine similarity)
- Search within a selected document **or** across all documents
- Grounded, streamed answers via Server-Sent Events (SSE)
- Source citations showing filename, page, chunk id, and a snippet
- Conversation history with a bounded window for follow-up questions
- Dark/light mode, upload progress, processing status, error/empty/loading states
- Document delete (removes PDF, vectors, and metadata)
- Anti-hallucination: refuses to answer when context is insufficient
- Backend + frontend test suites and a RAG evaluation harness

---

## Architecture

```mermaid
flowchart LR
    subgraph Frontend ["Next.js frontend"]
        UI[React UI]
        Q[TanStack Query]
    end

    subgraph Backend ["FastAPI backend"]
        API[API routes]
        DS[DocumentService]
        CS[ChatService]
        PL[RAGPipeline]
        LD[loader · PyMuPDF]
        CK[chunker]
        EM[embedding service · Ollama]
        VS[vector store · ChromaDB]
        RT[retriever + rerank]
        PR[prompts]
        LLM[LLM service · Ollama]
    end

    subgraph Storage ["Persistent storage"]
        PDFs[uploads/*.pdf]
        CHROMA[chroma/ · ChromaDB]
        META[data/documents.json]
    end

    subgraph Ollama ["Ollama (local)"]
        CHAT[MODEL chat]
        EMBED[MODEL embeddings]
    end

    UI -->|upload / list / delete| API
    UI -->|SSE stream| API
    API --> DS --> PL
    API --> CS --> PL
    PL --> LD --> CK --> EM --> VS --> CHROMA
    PL --> RT --> VS
    PL --> PR --> LLM
    DS --> PDFs
    DS --> META
    EM --> EMBED
    LLM --> CHAT
```

```mermaid
sequenceDiagram
    participant U as User
    participant F as Frontend
    participant B as Backend
    participant O as Ollama
    participant C as ChromaDB

    U->>F: Drop PDF
    F->>B: POST /api/documents/upload
    B->>C: store file + metadata (status=processing)
    B->>B: background task: extract → chunk → embed → store
    B->>O: /api/embed
    B->>C: collection.add(...)
    B->>C: status=processed
    F->>F: polls GET /api/documents until processed

    U->>F: Ask question
    F->>B: POST /api/chat (SSE)
    B->>O: /api/embed (query)
    B->>C: collection.query(...)
    B->>B: rerank + build grounded prompt
    B->>O: /api/chat (stream)
    O-->>B: tokens
    B-->>F: SSE events (sources → token → done)
    F->>U: streamed answer + citation cards
```

---

## How RAG works here

1. **Ingestion** — a PDF is parsed page-by-page (PyMuPDF). Text is split into chunks (default ~800 tokens, ~100 overlap) **within a single page** so every chunk keeps its page number. Each chunk is embedded with an Ollama embedding model and inserted into ChromaDB together with `{document_id, filename, page}` metadata.
2. **Retrieval** — your question is embedded with the same model and ChromaDB is queried with cosine similarity. If a document is selected, a `where` filter restricts the search. Retrieved chunks are optionally **re-ranked** by blending the vector score with lexical keyword overlap.
3. **Generation** — the top-k chunks are formatted as context and injected into a strict system prompt. The prompt instructs the model to answer *only* from the context, cite sources, and admit when information is missing. The chat model (Ollama) streams its answer back as SSE tokens; the retrieved chunks themselves become the citation cards shown in the UI.
4. **No hallucination** — if retrieval returns no chunks, the backend immediately returns the fixed response `"I couldn't find enough information in the uploaded documents to answer that reliably."` instead of calling the model with empty context.

---

## Prerequisites

- **Docker + Docker Compose** (recommended path) — or —
- **Node.js 18+** and **Python 3.11/3.12** for local development
- **Ollama** installed locally (or run it via the included Docker service)

> Windows note: ChromaDB needs prebuilt wheels. Use **Python 3.11 or 3.12** (3.13 lacks the `chroma-hnswlib`/native wheels and requires a C compiler). Python 3.12 is the recommended local version.

---

## Installation

### Local development

```bash
# 1) Clone / open the repo
cd pdf-chat

# 2) Backend
cd backend
python -m venv .venv
# Windows:
.\.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # optional; defaults work out of the box

# 3) Frontend
cd ../frontend
npm install
cp .env.example .env.local    # optional; defaults point at http://localhost:8000
```

### Docker

```bash
cd pdf-chat
docker compose up --build
```

Services:

| Service  | URL                          |
| -------- | ---------------------------- |
| Frontend | http://localhost:3000        |
| Backend  | http://localhost:8000        |
| Ollama   | http://localhost:11434       |

Volumes persist uploaded PDFs, the Chroma database, document metadata, and Ollama model data across restarts.

---

## Ollama & model setup

**Local (non-Docker) install:**

1. Install Ollama from <https://ollama.com/download>.
2. Start it: `ollama serve` (or the desktop app / service).
3. Pull the models:

```bash
ollama pull llama3.1        # chat model (or llama3.2, qwen2.5, mistral, ...)
ollama pull nomic-embed-text  # embedding model (or mxbai-embed-large, ...)
```

4. Verify: `curl http://localhost:11434/api/tags`

**Via Docker:** the `ollama` service is included in `docker-compose.yml`. Pull models from inside the container:

```bash
docker compose exec ollama ollama pull llama3.1
docker compose exec ollama ollama pull nomic-embed-text
```

The Docker image pull of these two models is roughly 5 GB; subsequent `docker compose up` runs keep them cached in the `ollama_data` volume.

> Defaults are `OLLAMA_CHAT_MODEL=llama3.1` and `OLLAMA_EMBED_MODEL=nomic-embed-text`. Any model name works — set them via environment variables.

---

## API endpoints

| Method | Endpoint                        | Description                                    |
| ------ | ------------------------------- | ---------------------------------------------- |
| `GET`  | `/api/health`                   | Backend + Ollama status, configured models     |
| `POST` | `/api/documents/upload`         | Upload PDF(s). Returns `202` + document info   |
| `GET`  | `/api/documents`                | List all documents with processing status      |
| `GET`  | `/api/documents/{id}`           | Single document metadata                       |
| `DELETE` | `/api/documents/{id}`         | Delete PDF + vectors + metadata                |
| `POST` | `/api/chat`                     | Streamed RAG chat (SSE)                        |

### Upload

```bash
curl -X POST http://localhost:8000/api/documents/upload \
  -F "file=@paper.pdf;type=application/pdf"
```

Response (`202`):

```json
{
  "id": "6f3c0b1a2d9e4c5f8a7b0c1d2e3f4a5b",
  "filename": "paper.pdf",
  "page_count": null,
  "chunk_count": null,
  "status": "processing",
  "error": null,
  "size_bytes": 123456,
  "created_at": "2026-01-01T12:00:00Z"
}
```

Processing runs in the background; poll `GET /api/documents` until `status` becomes `processed` (the frontend does this automatically every 2 s).

### Chat (SSE)

```bash
curl -N -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"document_id": null, "question": "What is the main contribution of the paper?"}'
```

Request body:

```json
{
  "document_id": "6f3c...",   // or null to search all documents
  "question": "What is attention?",
  "history": [
    { "role": "user", "content": "What is gradient descent?" },
    { "role": "assistant", "content": "It is an optimization algorithm." }
  ]
}
```

Streamed events:

```
event: start
data: {"document_id":"...","question":"..."}

event: sources
data: {"sources":[{"document_id":"...","filename":"paper.pdf","page":4,"chunk_id":"...","snippet":"..."}]}

event: token
data: {"token":"The paper's main"}

event: token
data: {"token":" contribution is ..."}

event: done
data: {"answer":"The paper's main contribution is ...","sources":[{"filename":"paper.pdf","page":4,...}]}
```

On failure the server emits:

```
event: error
data: {"message":"Could not generate an answer: ..."}
```

---

## Environment variables

| Variable | Default | Description |
| --- | --- | --- |
| `BACKEND_PORT` | `8000` | Backend host port (docker-compose) |
| `FRONTEND_PORT` | `3000` | Frontend host port (docker-compose) |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server (use `http://ollama:11434` in compose) |
| `OLLAMA_CHAT_MODEL` | `llama3.1` | Chat/completion model |
| `OLLAMA_EMBED_MODEL` | `nomic-embed-text` | Embedding model |
| `OLLAMA_EMBED_INPUT_TYPE` | *(empty)* | Optional `input_type` sent for document embeddings (e.g. `search_document` for nomic) |
| `RAG_TOP_K` | `5` | Number of chunks retrieved |
| `RAG_RERANK` | `true` | Blend vector + lexical overlap re-ranking |
| `CHUNK_SIZE` | `800` | Target chunk size in tokens |
| `CHUNK_OVERLAP` | `100` | Chunk overlap in tokens |
| `MAX_HISTORY_MESSAGES` | `8` | Recent chat messages sent to the LLM |
| `MAX_UPLOAD_SIZE_MB` | `50` | Maximum PDF upload size |
| `CORS_ORIGINS` | `*` | Comma-separated allowed origins |

Frontend (`frontend/.env.local`):

| Variable | Default | Description |
| --- | --- | --- |
| `NEXT_PUBLIC_API_BASE_URL` | `http://localhost:8000` | Backend base URL |
| `NEXT_PUBLIC_MAX_UPLOAD_SIZE_MB` | `50` | Client-side size check (mirror of backend) |

No real secrets are used or required — everything is local.

---

## Project structure

```
pdf-chat/
├── frontend/                 # Next.js + React + TypeScript + Tailwind
│   ├── app/                  # layout, providers, chat page
│   ├── components/           # Sidebar, DocumentList, UploadDropzone,
│   │                         #   ChatWindow, ChatMessage, SourceCitation,
│   │                         #   ChatInput, Markdown, EmptyState, ...
│   ├── hooks/                # useDocuments, useChat, useTheme
│   ├── lib/                  # API client + SSE parser
│   ├── types/                # shared TypeScript types
│   └── tests/                # Vitest + Testing Library
│
├── backend/                  # FastAPI + LangChain splitting + ChromaDB
│   ├── app/
│   │   ├── api/              # documents.py, chat.py (routes only)
│   │   ├── rag/              # loader, chunker, embeddings, vector_store,
│   │   │                     #   retriever, prompts, llm, pipeline
│   │   ├── services/         # document_service, chat_service (business logic)
│   │   ├── models/           # Pydantic schemas
│   │   ├── utils/            # structured JSON logging
│   │   ├── config.py         # env-driven settings
│   │   ├── dependencies.py   # DI wiring
│   │   └── main.py           # FastAPI app factory
│   ├── evaluation/           # RAG evaluation harness + sample dataset
│   ├── tests/                # pytest suite + integration test
│   ├── uploads/              # stored PDFs (gitignored)
│   ├── chroma/               # persisted ChromaDB (gitignored)
│   └── data/                 # document metadata JSON (gitignored)
│
├── docker-compose.yml
├── .env.example
└── README.md
```

Business logic lives in **services** and **rag** modules; API routes are thin adapters that validate input and return HTTP responses.

---

## How ingestion works

1. `POST /api/documents/upload` validates the file (`.pdf` extension, non-empty, ≤ `MAX_UPLOAD_SIZE_MB`), saves it as `uploads/{uuid}.pdf`, writes a metadata record (`status: processing`), and schedules a background task.
2. The task calls `RAGPipeline.ingest()`:
   - **loader** — PyMuPDF extracts text per page, preserving `page_number`. Empty pages are kept (they produce no chunks); scanned/image-only PDFs raise a clear "OCR is not implemented in V1" error; encrypted/corrupt PDFs are rejected.
   - **chunker** — splits each page independently (never across pages) so chunk↔page association is never lost, with configurable size/overlap.
   - **embeddings** — each chunk is embedded via Ollama `/api/embed`.
   - **vector_store** — chunks are inserted into ChromaDB with `{document_id, filename, page}` metadata using cosine space.
3. The record is updated to `processed` (or `failed` with a readable error) and the frontend's polling picks it up.

---

## How retrieval works

1. The question is embedded with the same model.
2. `collection.query(query_embeddings=[...], n_results=2×TOP_K, where={"document_id": id}?)` returns candidate chunks.
3. If `RAG_RERANK=true`, each candidate's score is blended `0.6·cosine + 0.4·lexical_overlap` with the question and re-sorted.
4. The top `RAG_TOP_K` chunks become the grounded context and the citation sources.

---

## How citations work

Every chunk stores `{chunk_id, document_id, filename, page}` in ChromaDB. Whatever is retrieved is returned in the `sources` SSE event and in the final `done` event. The frontend renders each source as a **citation card**:

```
┌─────────────────────────────────┐
│ 📖 paper.pdf           ▾        │
│    page 4                       │
└─────────────────────────────────┘
```

Clicking a card expands it to show the relevant source snippet plus the chunk/document IDs. Citations are therefore always derived from what was actually retrieved — never invented by the model.

---

## Tests

**Backend** (pytest):

```bash
cd backend
.\.venv\Scripts\python -m pytest
```

Covers PDF extraction, chunking, metadata preservation, vector storage/retrieval, prompt construction, API validation, document lifecycle, and a full **integration test** (upload → process → chat → verify sources → delete) using offline fakes for embeddings and the LLM — no Ollama needed.

**Frontend** (Vitest + Testing Library):

```bash
cd frontend
npm test
```

Covers `ChatInput`, `SourceCitation`, `DocumentList`, and `UploadDropzone` interactions (Enter-to-send, streaming/stop, deletion, file validation, citation expansion).

---

## RAG evaluation

`backend/evaluation/evaluate.py` measures retrieval and generation quality against a dataset like:

```json
{
  "questions": [
    {
      "question": "What does the attention mechanism do?",
      "expected_answer": "...",
      "expected_sources": ["transformers.pdf:1"]
    }
  ]
}
```

```bash
cd backend
.\.venv\Scripts\python -m evaluation.evaluate --data evaluation/dataset.json
# optional: --document-id <id> to restrict to one document
```

Metrics reported:

- **retrieval hit rate** — fraction of questions whose expected source was retrieved
- **source hit rate** — fraction of expected `filename:page` pairs found
- **answer generation success** — whether the LLM produced a non-empty answer

The dataset format is designed so richer metrics (faithfulness, answer similarity, MRR, etc.) can be layered on later.

---

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `Upload failed: Ollama embedding request failed (status 404)` | Embedding model not pulled. Run `ollama pull nomic-embed-text`. |
| `Could not generate an answer: ... Ollama chat request failed (status 404)` | Chat model not pulled. Run `ollama pull llama3.1`. |
| Backend logs `Could not reach Ollama` | Start Ollama (`ollama serve`) or, in Docker, wait for the `ollama` health check. |
| `This PDF appears to be scanned or image-based...` | The PDF has no extractable text layer. OCR is not implemented in V1 — use a text-based PDF. |
| Chroma install fails on Windows/Python 3.13 | Use Python 3.11/3.12 (ChromaDB ships wheels for those), or run everything via Docker. |
| Answers say "couldn't find enough information" | The question isn't covered by the retrieved chunks. Try rephrasing, reduce `RAG_TOP_K`, or upload more relevant pages. |
| Slow first answer | First model load into memory is slow; subsequent calls are faster. |
| Ports already in use | Change `BACKEND_PORT` / `FRONTEND_PORT` in `.env` before `docker compose up`. |
| `npm install` resolves version conflicts | Delete `frontend/package-lock.json` and `node_modules`, re-run `npm install`. |

---

## Future improvements

- OCR (Tesseract/RapidOCR) for scanned and image-only PDFs
- Async ingestion with per-document progress via WebSockets instead of polling
- Cross-encoder re-ranker for higher retrieval precision
- Retrieval-aware answer evaluation: faithfulness, answer similarity, MRR/nDCG
- Multi-user auth and per-user collections
- Document versioning and re-indexing on re-upload
- Chunk re-splitting heuristics (sentence-aware, table-aware)
- Streaming citation highlighting (inline `[n]` markers mapped to sources)