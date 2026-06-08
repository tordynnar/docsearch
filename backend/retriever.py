"""Chroma + Ollama MMR retriever — shared by the agent at request time."""

import os
from pathlib import Path

from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings


def build_retriever():
    vectorstore_dir = Path(os.environ["VECTORSTORE_DIR"]).resolve()
    if not vectorstore_dir.exists():
        raise SystemExit(
            f"No vector store found at {vectorstore_dir}. "
            "Run `uv run python ingest.py` first."
        )

    embeddings = OpenAIEmbeddings(
        base_url=os.environ["OLLAMA_BASE_URL"],
        api_key=os.environ["OLLAMA_API_KEY"],
        model=os.environ["EMBED_MODEL"],
        check_embedding_ctx_length=False,
    )
    vs = Chroma(
        collection_name=os.environ["COLLECTION_NAME"],
        persist_directory=str(vectorstore_dir),
        embedding_function=embeddings,
    )
    return vs.as_retriever(
        search_type="mmr",
        search_kwargs={"k": 10, "fetch_k": 40},
    )
