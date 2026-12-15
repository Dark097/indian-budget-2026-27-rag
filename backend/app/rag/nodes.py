"""LangGraph RAG nodes: contextualize, retrieve, score-gate, rewrite, generate."""

from langchain_core.messages import HumanMessage, SystemMessage

from app.config import get_settings
from app.rag.state import RAGState
from app.services.embeddings import embed_query
from app.services.llm_router import (
    AllProvidersUnavailableError,
    build_extractive_fallback,
    get_llm_router,
)
from app.services.vectorstore import RetrievedChunk, get_vector_store

SYSTEM_PROMPT = """You are an accurate assistant for the Indian Union Budget 2026-27.
Answer the user's question using ONLY the provided official Budget 2026-27 context.
Rules:
1. Never invent figures, tax slabs, percentages, or dates. Preserve exact units (e.g., ₹ crore, %).
2. If the context does not contain enough information, clearly state that it is not in the provided Budget 2026-27 documents.
3. Cite supporting facts inline using the format [Document Title, p. X].
4. Keep your answer clear, structured, and concise."""


def _build_citations(chunks: list[RetrievedChunk]) -> list[dict]:
    """Generate deterministic citations from retrieved chunk metadata (deduplicated by doc+page)."""
    seen: set[tuple[str, int]] = set()
    citations: list[dict] = []
    for chunk in chunks:
        key = (chunk.doc_id, chunk.page)
        if key in seen:
            continue
        seen.add(key)
        citations.append(
            {
                "doc_id": chunk.doc_id,
                "doc_title": chunk.doc_title,
                "source_file": chunk.source_file,
                "page": chunk.page,
                "section": chunk.section,
                "content_type": chunk.content_type,
                "snippet": " ".join(chunk.text.split())[:260],
            }
        )
    return citations


def contextualize_node(state: RAGState) -> dict:
    """Rewrite follow-up questions into standalone queries only when history exists."""
    question = state["question"]
    history = state.get("chat_history") or []
    if not history:
        return {"standalone_question": question, "retry_count": 0}

    history_text = "\n".join(f"{t.role.upper()}: {t.content}" for t in history[-4:])
    messages = [
        SystemMessage(
            content=(
                "Rewrite the latest user question into a concise standalone search query "
                "for the Indian Union Budget 2026-27. Output ONLY the rewritten query."
            )
        ),
        HumanMessage(content=f"Conversation:\n{history_text}\n\nLatest question: {question}"),
    ]
    try:
        resp = get_llm_router().generate(messages)
        rewritten = resp.content.strip() or question
        return {"standalone_question": rewritten[:300], "retry_count": 0}
    except AllProvidersUnavailableError:
        return {"standalone_question": question, "retry_count": 0}


def retrieve_node(state: RAGState) -> dict:
    """Run hybrid BM25 + dense cosine RRF retrieval against the unified store."""
    settings = get_settings()
    query = state.get("standalone_question") or state["question"]
    doc_filter = state.get("doc_filter")
    query_vec = embed_query(query)
    docs = get_vector_store().search_hybrid(
        query=query,
        query_vec=query_vec,
        top_k=settings.retrieval_top_k,
        doc_filter=doc_filter,
    )
    return {"documents": docs}


def grade_documents_node(state: RAGState) -> dict:
    """Zero-LLM score gate checking dense cosine and BM25 thresholds."""
    docs = state.get("documents") or []
    if not docs:
        return {"is_relevant": False}

    top_dense = max(d.dense_score for d in docs)
    top_bm25 = max(d.bm25_score for d in docs)
    is_relevant = (top_dense >= 0.62) or (top_bm25 >= 3.0)
    return {"is_relevant": is_relevant}


def route_after_grade(state: RAGState) -> str:
    """Route to generation, single query rewrite, or out-of-scope response."""
    if state.get("is_relevant"):
        return "generate"
    if state.get("retry_count", 0) == 0:
        return "rewrite_query"
    return "no_relevant_data"


def rewrite_query_node(state: RAGState) -> dict:
    """Perform at most one LLM query expansion when initial retrieval scores are weak."""
    original = state.get("standalone_question") or state["question"]
    retry = state.get("retry_count", 0) + 1
    messages = [
        SystemMessage(
            content=(
                "Rephrase this search query using official Indian Union Budget / tax terminology "
                "to improve document retrieval. Output ONLY the improved query."
            )
        ),
        HumanMessage(content=original),
    ]
    try:
        resp = get_llm_router().generate(messages)
        improved = resp.content.strip() or original
        return {"standalone_question": improved[:300], "retry_count": retry}
    except AllProvidersUnavailableError:
        return {"standalone_question": original, "retry_count": retry}


def generate_node(state: RAGState) -> dict:
    """Generate a strictly grounded answer with deterministic citations or extractive fallback."""
    docs = state.get("documents") or []
    citations = _build_citations(docs)
    context_blocks = "\n\n---\n\n".join(
        f"[{d.doc_title}, p. {d.page} | Section: {d.section}]\n{d.text}" for d in docs
    )
    user_prompt = (
        f"Context from Official Indian Budget 2026-27 Documents:\n{context_blocks}\n\n"
        f"Question: {state.get('standalone_question') or state['question']}"
    )
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=user_prompt),
    ]

    try:
        resp = get_llm_router().generate(messages)
        return {
            "answer": resp.content,
            "citations": citations,
            "provider": resp.provider,
            "model": resp.model,
            "total_tokens": resp.total_tokens,
            "fallback_used": resp.fallback_used,
            "status": "ok",
        }
    except AllProvidersUnavailableError:
        return {
            "answer": build_extractive_fallback(docs),
            "citations": citations,
            "provider": "extractive",
            "model": "none",
            "total_tokens": 0,
            "fallback_used": True,
            "status": "extractive_fallback",
        }


def no_relevant_data_node(state: RAGState) -> dict:
    """Graceful refusal when no relevant passages exist in the Budget 2026-27 PDFs."""
    return {
        "answer": (
            "I could not find relevant information about that in the provided "
            "Indian Union Budget 2026-27 documents (Budget Speech, Tax Memorandum, "
            "Budget at a Glance, and Fiscal Policy Statements)."
        ),
        "citations": [],
        "provider": "none",
        "model": "none",
        "total_tokens": 0,
        "fallback_used": False,
        "status": "no_relevant_data",
    }
