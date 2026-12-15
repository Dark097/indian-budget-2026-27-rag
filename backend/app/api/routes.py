"""FastAPI routes for health, documents, chat, and session management."""

import os

import psutil
from fastapi import APIRouter, Request
from fastapi.concurrency import run_in_threadpool
from slowapi import Limiter

from app.api.schemas import (
    ChatRequest,
    ChatResponse,
    DocumentInfo,
    HealthResponse,
    SessionClearResponse,
)
from app.config import get_settings
from app.rag.graph import run_rag_query
from app.services.memory import get_session_memory
from app.services.vectorstore import get_vector_store

router = APIRouter(prefix="/api", tags=["rag"])


def get_trusted_client_ip(request: Request) -> str:
    """Extract client IP behind Render's reverse proxy via X-Forwarded-For."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


limiter = Limiter(key_func=get_trusted_client_ip)


def _current_rss_mb() -> float:
    process = psutil.Process(os.getpid())
    return round(process.memory_info().rss / (1024 * 1024), 2)


@router.get("/health", response_model=HealthResponse)
def health_check(request: Request) -> HealthResponse:
    """Health, index metadata, and process RSS memory check."""
    settings = get_settings()
    store = get_vector_store()
    return HealthResponse(
        status="ok",
        embedding_model=settings.embedding_model_name,
        index_version=store.meta.get("index_version"),
        chunk_count=len(store.chunks),
        startup_seconds=getattr(request.app.state, "startup_seconds", None),
        rss_mb=_current_rss_mb(),
    )


@router.get("/documents", response_model=list[DocumentInfo])
def list_documents() -> list[DocumentInfo]:
    """List all indexed Budget 2026-27 PDFs and chunk counts."""
    return [DocumentInfo(**d) for d in get_vector_store().list_documents()]


@router.post("/chat", response_model=ChatResponse)
@limiter.limit(lambda: f"{get_settings().rate_limit_per_minute}/minute")
async def chat_endpoint(request: Request, payload: ChatRequest) -> ChatResponse:
    """Run a grounded RAG turn in a worker thread to keep the event loop non-blocking."""
    doc_filter = None if payload.doc_filter in (None, "all") else payload.doc_filter
    result = await run_in_threadpool(
        run_rag_query,
        session_id=payload.session_id,
        question=payload.message,
        doc_filter=doc_filter,
    )
    return ChatResponse(session_id=payload.session_id, **result)


@router.delete("/session/{session_id}", response_model=SessionClearResponse)
def clear_session(session_id: str) -> SessionClearResponse:
    """Clear conversation history for a given session_id."""
    cleared = get_session_memory().clear_session(session_id.strip())
    return SessionClearResponse(session_id=session_id.strip(), cleared=cleared)
