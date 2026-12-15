"""LangGraph RAG state definition."""

from typing import TypedDict

from app.services.memory import ChatTurn
from app.services.vectorstore import RetrievedChunk


class RAGState(TypedDict, total=False):
    """State passed between LangGraph nodes during a single RAG turn."""

    question: str
    standalone_question: str
    doc_filter: str | None
    chat_history: list[ChatTurn]
    documents: list[RetrievedChunk]
    is_relevant: bool
    retry_count: int
    answer: str
    citations: list[dict]
    provider: str
    model: str
    total_tokens: int
    fallback_used: bool
    status: str  # "ok" | "extractive_fallback" | "no_relevant_data"
