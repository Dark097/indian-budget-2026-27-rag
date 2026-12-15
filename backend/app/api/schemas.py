"""Pydantic request and response schemas for the Budget 2026-27 RAG API."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator

DocFilterType = Literal[
    "all",
    "budget_speech",
    "tax_memo",
    "budget_at_a_glance",
    "fiscal_policy",
]


class ChatRequest(BaseModel):
    """User chat payload."""

    session_id: str = Field(..., min_length=1, max_length=64)
    message: str = Field(..., min_length=1, max_length=500)
    doc_filter: DocFilterType | None = None

    @field_validator("session_id", "message")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace.")
        return cleaned


class CitationItem(BaseModel):
    """Verified source citation from retrieved SQLite metadata."""

    doc_id: str
    doc_title: str
    source_file: str
    page: int
    section: str
    content_type: str
    snippet: str


class ChatResponse(BaseModel):
    """Structured RAG response returned to clients."""

    session_id: str
    answer: str
    citations: list[CitationItem]
    provider: str
    model: str
    total_tokens: int
    fallback_used: bool
    status: str
    cached: bool


class DocumentInfo(BaseModel):
    """Metadata summary for an indexed PDF document."""

    doc_id: str
    doc_title: str
    source_file: str
    chunk_count: int


class HealthResponse(BaseModel):
    """Service health, index, and memory telemetry."""

    status: str
    embedding_model: str
    index_version: str | None
    chunk_count: int
    startup_seconds: float | None
    rss_mb: float


class SessionClearResponse(BaseModel):
    """Response after clearing a user's session history."""

    session_id: str
    cleared: bool


class ErrorResponse(BaseModel):
    """User-safe error payload (never contains tracebacks or secrets)."""

    error_code: str
    message: str
