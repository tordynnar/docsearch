"""pydantic-ai Agent with a retrieve_docs tool wired to the Chroma MMR retriever."""

import asyncio
import os

from langchain_core.documents import Document
from pydantic_ai import Agent
from pydantic_ai.messages import ToolReturn
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider
from pydantic_ai.ui.vercel_ai.response_types import SourceUrlChunk

from retriever import build_retriever

SYSTEM_PROMPT = (
    "You are a helpful assistant answering questions about the user's documents. "
    "Use only the provided context. If the answer is not in the context, say you "
    "don't know — do not invent facts. "
    "Always call the `retrieve_docs` tool exactly once with the user's question "
    "before you answer, then base your answer strictly on the returned context."
)


def _format_docs(docs: list[Document]) -> str:
    return "\n\n".join(f"[{i + 1}] {d.page_content}" for i, d in enumerate(docs))


def _source_label(doc: Document) -> str:
    src = doc.metadata.get("source", "unknown")
    page = doc.metadata.get("page_number")
    return f"{src} (page {page})" if page else src


def _dedupe_sources(docs: list[Document]) -> list[Document]:
    seen: set[str] = set()
    out: list[Document] = []
    for d in docs:
        label = _source_label(d)
        if label not in seen:
            seen.add(label)
            out.append(d)
    return out


_retriever = build_retriever()

model = OpenAIChatModel(
    os.environ["CHAT_MODEL"],
    provider=OpenAIProvider(
        base_url=os.environ["OLLAMA_BASE_URL"],
        api_key=os.environ["OLLAMA_API_KEY"],
    ),
)

agent = Agent(model, system_prompt=SYSTEM_PROMPT)


@agent.tool_plain
async def retrieve_docs(query: str) -> ToolReturn:
    """Retrieve the most relevant chunks from the user's indexed documents."""
    docs: list[Document] = await asyncio.to_thread(_retriever.invoke, query)
    context = _format_docs(docs)
    unique = _dedupe_sources(docs)
    sources = [
        SourceUrlChunk(
            sourceId=f"src-{i}",
            url=f"file://{d.metadata.get('source', 'unknown')}",
            title=_source_label(d),
        )
        for i, d in enumerate(unique)
    ]
    return ToolReturn(return_value=context, metadata=sources)
