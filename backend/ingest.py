"""Scan DOCS_DIR, parse every file with unstructured, chunk, embed via Ollama,
and persist a Chroma vector store at VECTORSTORE_DIR.

Reset-and-rebuild: the existing store is wiped on every run so the index is
always a faithful snapshot of DOCS_DIR.
"""

import os
import shutil
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_unstructured import UnstructuredLoader

load_dotenv()

DOCS_DIR = Path(os.environ["DOCS_DIR"]).resolve()
VECTORSTORE_DIR = Path(os.environ["VECTORSTORE_DIR"]).resolve()
COLLECTION_NAME = os.environ["COLLECTION_NAME"]


def discover_files(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*") if p.is_file() and not p.name.startswith("."))


def scrub_metadata(docs: list[Document]) -> list[Document]:
    # Chroma only accepts scalar metadata values; unstructured emits nested dicts
    # (PDF coordinates, etc.) that need to be dropped before upsert.
    for d in docs:
        d.metadata = {k: v for k, v in d.metadata.items() if isinstance(v, (str, int, float, bool))}
    return docs


def main() -> None:
    if not DOCS_DIR.exists():
        raise SystemExit(f"DOCS_DIR does not exist: {DOCS_DIR}")

    files = discover_files(DOCS_DIR)
    if not files:
        raise SystemExit(f"No files found under {DOCS_DIR}")

    print(f"Found {len(files)} file(s) under {DOCS_DIR}")

    # Load files one at a time so a failure on file N doesn't drop the rest,
    # and so we can report per-file outcomes. Use unstructured's title-based
    # chunking — it merges short elements (single words, headings) into
    # ~1000-char chunks with real semantic content, which is what we want for
    # embedding. Skipping the LangChain text splitter entirely.
    raw_docs: list[Document] = []
    seen_sources: set[str] = set()
    for path in files:
        try:
            loader = UnstructuredLoader(
                file_path=str(path),
                chunking_strategy="by_title",
                max_characters=1000,
                new_after_n_chars=800,
                combine_text_under_n_chars=500,
            )
            file_docs = loader.load()
        except Exception as e:
            print(f"  SKIP   {path.relative_to(DOCS_DIR)}: {type(e).__name__}: {e}")
            continue

        if not file_docs:
            print(f"  EMPTY  {path.relative_to(DOCS_DIR)} (no text extracted)")
            continue

        rel = str(path.relative_to(DOCS_DIR))
        for d in file_docs:
            d.metadata["source"] = rel
        seen_sources.add(rel)
        raw_docs.extend(file_docs)
        print(f"  ok     {rel}: {len(file_docs)} chunk(s)")

    if not raw_docs:
        raise SystemExit("No documents successfully parsed.")

    chunks = scrub_metadata(raw_docs)

    per_source = Counter(c.metadata.get("source", "?") for c in chunks)
    print(f"Total: {len(chunks)} chunks across {len(per_source)} source(s)")
    skipped = {str(p.relative_to(DOCS_DIR)) for p in files} - seen_sources
    if skipped:
        print(f"Skipped/empty: {sorted(skipped)}")

    if VECTORSTORE_DIR.exists():
        print(f"Resetting existing vector store at {VECTORSTORE_DIR}")
        shutil.rmtree(VECTORSTORE_DIR)

    embeddings = OpenAIEmbeddings(
        base_url=os.environ["OLLAMA_BASE_URL"],
        api_key=os.environ["OLLAMA_API_KEY"],
        model=os.environ["EMBED_MODEL"],
        check_embedding_ctx_length=False,
    )

    print("Embedding and writing to Chroma...")
    Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name=COLLECTION_NAME,
        persist_directory=str(VECTORSTORE_DIR),
    )
    print(f"Done. Vector store at {VECTORSTORE_DIR}")


if __name__ == "__main__":
    main()
