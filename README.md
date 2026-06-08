# doc-chat (pydantic-ai)

Local semantic-search chatbot over your own documents. The backend ingests files from a folder, embeds them with Ollama, stores them in a local Chroma vector database, and serves a `/chat` endpoint backed by a [pydantic-ai](https://ai.pydantic.dev/) agent with a `retrieve_docs` tool. The frontend is a Vite + React UI built on the Vercel AI SDK.

Everything runs locally — no cloud LLM provider required.

## Architecture

```
┌──────────────┐    HTTP/stream     ┌───────────────────────┐    tool call    ┌─────────────────────┐
│  React UI    │ ──────────────────▶│  FastAPI + pydantic-ai│ ───────────────▶│  Chroma (MMR)       │
│  Vercel AI   │   /chat            │  Agent                │   retrieve_docs │  + Ollama embeddings│
└──────────────┘                    └───────────┬───────────┘                 └─────────────────────┘
                                                │
                                                ▼
                                        ┌──────────────────┐
                                        │  Ollama (chat)   │
                                        └──────────────────┘
```

- **`backend/ingest.py`** — scans `DOCS_DIR`, parses files with `unstructured` (txt/md/pdf/docx/pptx), chunks by title, embeds via Ollama, and writes to Chroma at `VECTORSTORE_DIR`. The store is wiped and rebuilt on every run.
- **`backend/retriever.py`** — opens the same Chroma store and returns an MMR retriever (`k=10`, `fetch_k=40`).
- **`backend/agent.py`** — pydantic-ai `Agent` wired to an Ollama-hosted chat model with a single `retrieve_docs` tool. Tool returns formatted context plus `SourceUrlChunk` metadata so the UI can render citations.
- **`backend/main.py`** — FastAPI app exposing `GET /` (health) and `POST /chat` (Vercel AI UI message stream via `VercelAIAdapter`).
- **`frontend/`** — Vite + React app using `@ai-sdk/react`'s `useChat` against `http://localhost:8000/chat`.

## Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) for backend deps
- Node 18+ for the frontend
- [Ollama](https://ollama.com/) running locally with the chat and embedding models you configure in `.env` pulled (e.g. `ollama pull nomic-embed-text:v1.5`)

## Backend setup

```bash
cd backend
cp .env.example .env          # adjust models / paths as needed
uv sync                       # installs runtime + dev deps
uv run python make_samples.py # optional: drop sample .txt/.docx/.pdf into ./docs
uv run python ingest.py       # build the Chroma vector store
uv run uvicorn main:app --reload --port 8000
```

### Environment variables

| Variable           | Purpose                                        |
| ------------------ | ---------------------------------------------- |
| `OLLAMA_BASE_URL`  | OpenAI-compatible Ollama endpoint (e.g. `http://localhost:11434/v1`) |
| `OLLAMA_API_KEY`   | Placeholder key for the OpenAI client (`ollama`) |
| `EMBED_MODEL`      | Ollama embedding model                         |
| `CHAT_MODEL`       | Ollama chat model                              |
| `DOCS_DIR`         | Folder of source documents to ingest           |
| `VECTORSTORE_DIR`  | Where Chroma persists its data                 |
| `COLLECTION_NAME`  | Chroma collection name                         |

## Frontend setup

```bash
cd frontend
npm install
npm run dev          # http://localhost:5173
```

The backend CORS config allows `http://localhost:5173`; change it in `backend/main.py` if you serve the UI elsewhere.

## Usage

1. Drop your documents into `backend/docs/` (or whatever `DOCS_DIR` points at).
2. Re-run `uv run python ingest.py` to rebuild the index.
3. Open the UI and ask questions. The agent always calls `retrieve_docs` first and answers strictly from the returned context.

## Project layout

```
backend/        FastAPI + pydantic-ai agent, ingest, retriever
  docs/         Source documents (ignored by git)
  vectorstore/  Persisted Chroma store (ignored by git)
frontend/       Vite + React UI
tests/          (placeholder)
```
