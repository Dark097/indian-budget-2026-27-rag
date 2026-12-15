"""Compiled LangGraph RAG workflow shared by CLI and FastAPI."""

from functools import lru_cache

from langgraph.graph import END, START, StateGraph

from app.rag.nodes import (
    contextualize_node,
    generate_node,
    grade_documents_node,
    no_relevant_data_node,
    retrieve_node,
    rewrite_query_node,
    route_after_grade,
)
from app.rag.state import RAGState
from app.services.cache import get_exact_cache
from app.services.memory import get_session_memory
from app.services.vectorstore import get_vector_store


@lru_cache(maxsize=1)
def get_rag_graph():
    """Compile and cache the LangGraph StateGraph once per process."""
    builder = StateGraph(RAGState)
    builder.add_node("contextualize", contextualize_node)
    builder.add_node("retrieve", retrieve_node)
    builder.add_node("grade_documents", grade_documents_node)
    builder.add_node("rewrite_query", rewrite_query_node)
    builder.add_node("generate", generate_node)
    builder.add_node("no_relevant_data", no_relevant_data_node)

    builder.add_edge(START, "contextualize")
    builder.add_edge("contextualize", "retrieve")
    builder.add_edge("retrieve", "grade_documents")
    builder.add_conditional_edges(
        "grade_documents",
        route_after_grade,
        {
            "generate": "generate",
            "rewrite_query": "rewrite_query",
            "no_relevant_data": "no_relevant_data",
        },
    )
    builder.add_edge("rewrite_query", "retrieve")
    builder.add_edge("generate", END)
    builder.add_edge("no_relevant_data", END)
    return builder.compile()


def run_rag_query(
    session_id: str,
    question: str,
    doc_filter: str | None = None,
) -> dict:
    """Execute a full RAG turn with bounded session memory and standalone exact-match cache."""
    memory = get_session_memory()
    history = memory.get_history(session_id)
    index_version = get_vector_store().meta.get("index_version", "v1")
    cache = get_exact_cache()

    # Exact-match cache is ONLY used for standalone queries (empty conversation history)
    if not history:
        cached = cache.get(question, doc_filter, index_version)
        if cached is not None:
            memory.append_turn(session_id, question, cached["answer"])
            cached["cached"] = True
            return cached

    result = get_rag_graph().invoke(
        {
            "question": question,
            "doc_filter": doc_filter,
            "chat_history": history,
        }
    )

    response = {
        "answer": result["answer"],
        "citations": result.get("citations", []),
        "provider": result.get("provider", "none"),
        "model": result.get("model", "none"),
        "total_tokens": result.get("total_tokens", 0),
        "fallback_used": result.get("fallback_used", False),
        "status": result.get("status", "ok"),
        "cached": False,
    }

    memory.append_turn(session_id, question, response["answer"])
    if not history and response["status"] == "ok":
        cache.set(question, doc_filter, index_version, response)

    return response
