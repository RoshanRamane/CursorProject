from app.config import settings
from app.ollama_client import ollama_client
from app.retrieval.vector_store import vector_store
from app.schemas import ChatResponse, SourceCitation

SYSTEM_PROMPT = """You are a helpful assistant that answers questions using ONLY the provided document context.

Rules:
- Base your answer strictly on the context below.
- If the context does not contain enough information, say you do not know based on the provided documents.
- Cite sources using the format [Source N] where N matches the numbered context blocks.
- Be concise and accurate."""


def _build_context_block(hits: list[dict]) -> tuple[str, list[SourceCitation]]:
    context_parts: list[str] = []
    sources: list[SourceCitation] = []

    for index, hit in enumerate(hits, start=1):
        page_label = f", page {hit['page']}" if hit["page"] is not None else ""
        header = f"[Source {index}] {hit['filename']}{page_label}"
        context_parts.append(f"{header}\n{hit['text']}")
        sources.append(
            SourceCitation(
                document_id=hit["document_id"],
                filename=hit["filename"],
                page=hit["page"],
                chunk_index=hit["chunk_index"],
                score=hit["score"],
                excerpt=hit["text"][:280] + ("..." if len(hit["text"]) > 280 else ""),
            )
        )

    return "\n\n---\n\n".join(context_parts), sources


async def answer_query(query: str, top_k: int | None = None) -> ChatResponse:
    k = top_k or settings.top_k
    hits = vector_store.query(query_text=query, top_k=k)

    if not hits:
        return ChatResponse(
            answer="No documents are indexed yet. Upload a PDF, DOCX, or TXT file first.",
            sources=[],
        )

    context, sources = _build_context_block(hits)
    user_prompt = f"""Context:
{context}

Question:
{query}

Answer using only the context above and cite [Source N] where relevant."""

    answer = await ollama_client.chat(SYSTEM_PROMPT, user_prompt)
    return ChatResponse(answer=answer, sources=sources)
