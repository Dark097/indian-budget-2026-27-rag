"""Modular vector & hybrid retrieval store backed by NumPy + SQLite + BM25."""

import re
import sqlite3
from abc import ABC, abstractmethod
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from rank_bm25 import BM25Okapi

from app.config import get_settings

TOKEN_PATTERN = re.compile(r"[a-z0-9]+(?:[.\-][a-z0-9]+)*")


def tokenize_for_bm25(text: str) -> list[str]:
    """Lowercase tokenizer preserving tax sections (115bac) and decimals (4.3)."""
    return TOKEN_PATTERN.findall(text.lower())


@dataclass(frozen=True)
class RetrievedChunk:
    """Single retrieved chunk with citation metadata and retrieval scores."""

    chunk_id: int
    doc_id: str
    doc_title: str
    source_file: str
    page: int
    section: str
    content_type: str
    text: str
    dense_score: float
    bm25_score: float
    rrf_score: float


class BaseVectorStore(ABC):
    """Abstract interface so NumPy+SQLite can be swapped for Qdrant/pgvector later."""

    @abstractmethod
    def search_dense(
        self,
        query_vec: np.ndarray,
        top_k: int = 5,
        doc_filter: str | None = None,
    ) -> list[RetrievedChunk]:
        """Search using dense cosine similarity only."""

    @abstractmethod
    def search_hybrid(
        self,
        query: str,
        query_vec: np.ndarray,
        top_k: int = 5,
        doc_filter: str | None = None,
    ) -> list[RetrievedChunk]:
        """Search using BM25 + dense cosine combined via Reciprocal Rank Fusion."""

    @abstractmethod
    def list_documents(self) -> list[dict]:
        """Return indexed document summaries."""


class NumpySQLiteHybridStore(BaseVectorStore):
    """Unified read-only NumPy + SQLite + BM25 store for dev and production."""

    def __init__(self, db_path: str, embeddings_path: str, rrf_k: int = 60) -> None:
        self.rrf_k = rrf_k
        self.embeddings = np.load(embeddings_path).astype(np.float32, copy=False)

        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        try:
            rows = conn.execute(
                """
                SELECT chunk_id, doc_id, doc_title, source_file, page, section, content_type, text
                FROM chunks
                ORDER BY chunk_id ASC
                """
            ).fetchall()
            meta_rows = conn.execute("SELECT key, value FROM meta").fetchall()
        finally:
            conn.close()

        self.meta = dict(meta_rows)
        self.chunks = [
            {
                "chunk_id": r[0],
                "doc_id": r[1],
                "doc_title": r[2],
                "source_file": r[3],
                "page": r[4],
                "section": r[5],
                "content_type": r[6],
                "text": r[7],
            }
            for r in rows
        ]
        if len(self.chunks) != self.embeddings.shape[0]:
            raise ValueError(
                f"Index mismatch: {len(self.chunks)} SQLite chunks vs {self.embeddings.shape[0]} embeddings"
            )

        tokenized_corpus = [tokenize_for_bm25(c["text"]) for c in self.chunks]
        self.bm25 = BM25Okapi(tokenized_corpus)

    def _eligible_mask(self, doc_filter: str | None) -> np.ndarray | None:
        if not doc_filter or doc_filter == "all":
            return None
        return np.array([c["doc_id"] == doc_filter for c in self.chunks], dtype=bool)

    def _to_retrieved(
        self, idx: int, dense_score: float, bm25_score: float, rrf_score: float
    ) -> RetrievedChunk:
        c = self.chunks[idx]
        return RetrievedChunk(
            chunk_id=c["chunk_id"],
            doc_id=c["doc_id"],
            doc_title=c["doc_title"],
            source_file=c["source_file"],
            page=c["page"],
            section=c["section"],
            content_type=c["content_type"],
            text=c["text"],
            dense_score=round(float(dense_score), 4),
            bm25_score=round(float(bm25_score), 4),
            rrf_score=round(float(rrf_score), 6),
        )

    def search_dense(
        self,
        query_vec: np.ndarray,
        top_k: int = 5,
        doc_filter: str | None = None,
    ) -> list[RetrievedChunk]:
        scores = self.embeddings @ query_vec
        mask = self._eligible_mask(doc_filter)
        if mask is not None:
            scores = np.where(mask, scores, -np.inf)

        top_indices = np.argsort(scores)[::-1][:top_k]
        return [
            self._to_retrieved(int(i), scores[i], 0.0, scores[i])
            for i in top_indices
            if np.isfinite(scores[i])
        ]

    def search_hybrid(
        self,
        query: str,
        query_vec: np.ndarray,
        top_k: int = 5,
        doc_filter: str | None = None,
    ) -> list[RetrievedChunk]:
        dense_scores = self.embeddings @ query_vec
        bm25_scores = self.bm25.get_scores(tokenize_for_bm25(query))

        mask = self._eligible_mask(doc_filter)
        if mask is not None:
            dense_scores = np.where(mask, dense_scores, -np.inf)
            bm25_scores = np.where(mask, bm25_scores, -np.inf)

        candidate_pool = min(max(top_k * 4, 20), len(self.chunks))
        dense_top = [int(i) for i in np.argsort(dense_scores)[::-1][:candidate_pool] if np.isfinite(dense_scores[i])]
        bm25_top = [int(i) for i in np.argsort(bm25_scores)[::-1][:candidate_pool] if bm25_scores[i] > 0]

        rrf_scores: dict[int, float] = {}
        for rank, idx in enumerate(dense_top, start=1):
            rrf_scores[idx] = rrf_scores.get(idx, 0.0) + 1.0 / (self.rrf_k + rank)
        for rank, idx in enumerate(bm25_top, start=1):
            rrf_scores[idx] = rrf_scores.get(idx, 0.0) + 1.0 / (self.rrf_k + rank)

        ranked_indices = sorted(rrf_scores.keys(), key=lambda idx: rrf_scores[idx], reverse=True)[:top_k]
        return [
            self._to_retrieved(idx, dense_scores[idx], bm25_scores[idx], rrf_scores[idx])
            for idx in ranked_indices
        ]

    def list_documents(self) -> list[dict]:
        counts: dict[str, dict] = {}
        for c in self.chunks:
            doc_id = c["doc_id"]
            if doc_id not in counts:
                counts[doc_id] = {
                    "doc_id": doc_id,
                    "doc_title": c["doc_title"],
                    "source_file": c["source_file"],
                    "chunk_count": 0,
                }
            counts[doc_id]["chunk_count"] += 1
        return list(counts.values())


@lru_cache(maxsize=1)
def get_vector_store() -> NumpySQLiteHybridStore:
    """Load and cache the unified NumPy + SQLite hybrid store."""
    settings = get_settings()
    return NumpySQLiteHybridStore(
        db_path=settings.index_db_path,
        embeddings_path=settings.embeddings_npy_path,
        rrf_k=settings.rrf_k,
    )
