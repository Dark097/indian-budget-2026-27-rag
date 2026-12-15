# Architectural Decision Records (ADR)

This document records key architectural decisions, why alternatives were rejected, and the trade-offs accepted for this project.

---

## ADR-001: NumPy + SQLite Instead of ChromaDB or Qdrant Cloud
- **Decision:** Use a single unified **NumPy (`embeddings.npy`) + SQLite (`index.sqlite`)** store behind a modular `BaseVectorStore` interface for both development and production.
- **Why:**
  1. **512 MB RAM Constraint:** ChromaDB pulls in heavy dependencies (`grpcio`, `opentelemetry`, `hnswlib`, `onnxruntime`) that increase OOM (Exit 137) risk on Render Free. For 4 fixed PDFs (~1,500–2,500 chunks $\times$ 384 floats $\approx$ ~3–4 MB), NumPy cosine similarity is exact, instantaneous (< 5 ms), and uses minimal RAM.
  2. **Zero-Maintenance Persistence:** Qdrant Cloud Free suspends clusters after 1 week of inactivity and deletes them after 4 weeks. Bundling `index.sqlite` + `embeddings.npy` inside the backend ensures zero data loss across restarts.
  3. **Single Implementation:** Avoids maintaining separate dev and prod vector stores.
- **Reversibility:** `BaseVectorStore` isolates storage details so migrating to Qdrant/pgvector later only requires changing `vectorstore.py` and `build_index.py`.

## ADR-002: Hybrid Retrieval (BM25 + Dense Vector via RRF)
- **Decision:** Combine dense cosine similarity (`BAAI/bge-small-en-v1.5` quantized ONNX via FastEmbed) with sparse BM25 (`rank-bm25`) using Reciprocal Rank Fusion (RRF).
- **Why:** Dense embeddings capture semantic intent (*"support for farmers"*), while BM25 guarantees exact matches on Indian tax sections (`115BAC`, `80C`), percentages, and crore figures in `memo.pdf` and `bag1.pdf`.
- **Verification:** Will be evaluated directly against dense-only retrieval in Phase 4 using `tests/eval_questions.json`.

## ADR-003: Single Bounded TTL Memory (`memory.py`) — No `MemorySaver`
- **Decision:** Remove LangGraph's built-in `MemorySaver` and use a single bounded `TTLCache` session manager (`backend/app/services/memory.py`).
- **Why:** Standard `MemorySaver` stores all `thread_id` checkpoints in RAM forever with no TTL or max-size eviction, causing memory leaks on multi-user web apps. Passing bounded `chat_history` directly into `RAGState` eliminates redundancy and protects the 512 MB RAM ceiling.

## ADR-004: Disable Semantic Caching for MVP
- **Decision:** Disable global semantic caching for the initial MVP. Only allow optional exact-match caching keyed by `(normalized_query, doc_filter, index_version)` when `chat_history` is empty.
- **Why:** Pre-graph semantic caching risks returning another user's context-dependent answer for follow-up questions (e.g., *"What about senior citizens?"*) or crossing document filters.

## ADR-005: Reasoning Effort & Multi-Provider LLM Failover
- **Decision:** Use Groq (`openai/gpt-oss-120b` $\rightarrow$ `openai/gpt-oss-20b`) with `reasoning_effort="low"` and `max_completion_tokens` caps, falling back to free-tier Gemini, and finally to deterministic extractive excerpts.
- **Why:** `gpt-oss` models are reasoning MoE models whose internal thinking tokens count against TPM limits. Capping reasoning effort preserves token budget while 60s cooldowns prevent repeated failed calls during `429` windows.

## ADR-006: Phase 0 Feasibility Testing in 512 MB Docker
- **Decision:** Validate dependency compatibility, FastEmbed `threads=1`, NumPy/SQLite, FastAPI startup, latency, and peak RAM (< 380 MB) inside a 512 MB Docker container **before** building ingestion or UI features.
- **Why:** Prevents discovering an OOM or dependency conflict late in Phase 5 after all features are written.
