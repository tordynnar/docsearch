"""pydantic-ai Agent with structured retrieve_docs + mandatory cite_sources."""

import asyncio
import os
from dataclasses import dataclass, field

from langchain_core.documents import Document
from pydantic import BaseModel
from pydantic_ai import Agent, ModelRetry, RunContext
from pydantic_ai.messages import ToolReturn
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider
from pydantic_ai.ui.vercel_ai.response_types import SourceUrlChunk

from retriever import build_retriever

SYSTEM_PROMPT = (
    "You are a helpful assistant answering questions about the user's documents. "
    "Use only the provided context. If the answer is not in the context, say you "
    "don't know — do not invent facts.\n\n"
    "Follow this workflow exactly on every user turn:\n"
    "1. Call `retrieve_docs` once with the user's question. You will get back a "
    "   list of chunks; each chunk has `text` and a unique `doc_index`.\n"
    "2. Decide which chunks you actually relied on to formulate your answer.\n"
    "3. Call `cite_sources` with the `doc_indices` of those chunks (and only "
    "   those — do not cite chunks you did not use).\n"
    "4. Only then write your answer, grounded strictly in the cited chunks.\n\n"
    "Do not mention `doc_index` in your reply — it's bookkeeping for the "
    "`cite_sources` tool, not user-facing."
)


class RetrievedChunk(BaseModel):
    text: str
    doc_index: int


class RetrieveResult(BaseModel):
    chunks: list[RetrievedChunk]


@dataclass
class ChatDeps:
    chunks: dict[int, Document] = field(default_factory=dict)
    cited: bool = False


def _source_label(doc: Document) -> str:
    src = doc.metadata.get("source", "unknown")
    page = doc.metadata.get("page_number")
    return f"{src} (page {page})" if page else src


_retriever = build_retriever()

model = OpenAIChatModel(
    os.environ["CHAT_MODEL"],
    provider=OpenAIProvider(
        base_url=os.environ["OLLAMA_BASE_URL"],
        api_key=os.environ["OLLAMA_API_KEY"],
    ),
)

agent = Agent(model, deps_type=ChatDeps, system_prompt=SYSTEM_PROMPT)


@agent.tool
async def retrieve_docs(ctx: RunContext[ChatDeps], query: str) -> RetrieveResult:
    """Retrieve the most relevant chunks from the user's indexed documents."""
    docs: list[Document] = await asyncio.to_thread(_retriever.invoke, query)
    ctx.deps.chunks.clear()
    ctx.deps.cited = False
    result: list[RetrievedChunk] = []
    for i, d in enumerate(docs):
        ctx.deps.chunks[i] = d
        result.append(RetrievedChunk(text=d.page_content, doc_index=i))
    return RetrieveResult(chunks=result)


@agent.tool
async def cite_sources(
    ctx: RunContext[ChatDeps], doc_indices: list[int]
) -> ToolReturn:
    """Record which retrieved chunks you actually used. Call BEFORE answering."""
    seen: set[str] = set()
    source_chunks: list[SourceUrlChunk] = []
    invalid: list[int] = []
    for i in doc_indices:
        doc = ctx.deps.chunks.get(i)
        if doc is None:
            invalid.append(i)
            continue
        label = _source_label(doc)
        if label in seen:
            continue
        seen.add(label)
        source_chunks.append(
            SourceUrlChunk(
                sourceId=f"src-{i}",
                url=f"file://{doc.metadata.get('source', 'unknown')}",
                title=label,
            )
        )

    if invalid:
        raise ModelRetry(
            f"Unknown doc_indices: {invalid}. Only cite indices returned by "
            f"retrieve_docs (currently {sorted(ctx.deps.chunks)})."
        )
    if not source_chunks:
        raise ModelRetry(
            "cite_sources requires at least one valid doc_index from the "
            "retrieve_docs result."
        )

    ctx.deps.cited = True
    return ToolReturn(return_value="acknowledged", metadata=source_chunks)


@agent.output_validator
async def require_citation(ctx: RunContext[ChatDeps], answer: str) -> str:
    if not ctx.deps.cited:
        raise ModelRetry(
            "You must call `cite_sources(doc_indices=[...])` with the indices "
            "of the chunks you used BEFORE producing the final answer."
        )
    return answer
