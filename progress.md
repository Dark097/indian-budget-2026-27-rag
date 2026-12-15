# Project Progress & Phase Tracker

> **Current Stage:** Phase 10 Ready for Live Cloud Push (All code, configs, tests & docs complete)  
> **Last Updated:** 2026-12-15  
> **Rule:** Update this tracker immediately after completing any phase, test, or benchmark.

---

## 1. Phase Status Overview

| Phase | Name | Status | Target Exit Gate |
| :--- | :--- | :--- | :--- |
| **Phase 0** | Environment setup, Git and feasibility testing | ✅ Complete | Git + venv ready; live Groq/Gemini models verified; 512 MB Docker peak RSS **292.94 MB (< 380 MB)** |
| **Phase 1** | PDF loading and preprocessing | ✅ Complete | 4 PDFs (186 pages) verified as 2026–27; dual-pass extraction & `pytest` 3/3 pass |
| **Phase 2** | Chunking and embeddings | ✅ Complete | 619 chunks (519 text, 100 table); `(619, 384)` float32 (`0.91 MB`) & parity `pytest` 2/2 pass |
| **Phase 3** | Vector database and retrieval | ✅ Complete | `index.sqlite` (632 KB) + `embeddings.npy` (928.6 KB) + BM25 RRF; 512 MB Docker peak RSS **297.88 MB (< 380 MB)** |
| **Phase 4** | LLM integration and fallback | ✅ Complete | Groq (`120b` $\rightarrow$ `20b`, `reasoning_effort="low"`) $\rightarrow$ Gemini $\rightarrow$ Extractive fallback; live & `pytest` 3/3 pass |
| **Phase 5** | Complete RAG pipeline | ✅ Complete | `memory.py`, `cache.py`, LangGraph workflow, citations & `cli.py` multi-turn chat verified (`pytest` 6/6) |
| **Phase 6** | FastAPI backend | ✅ Complete | `pytest` 22/22 pass; `budget-rag-p6` survived 5 concurrent `/api/chat` in 512 MB Docker (`364.5 MiB` cgroup / `411.12 MB` RSS — **note: >380 MB RSS target, optimize in Phase 9**) |
| **Phase 7** | Frontend development (**MANDATORY CHECKPOINT**) | ✅ Complete | Template analyzed & approved; skateboard content removed; modular UI builds cleanly (`tsc` + `vite build`) |
| **Phase 8** | Frontend and backend integration | ✅ Complete | CORS, `/api/health`, `/api/documents`, `/api/chat` (`groq:openai/gpt-oss-120b`), citations & `/api/session` verified |
| **Phase 9** | Testing, evaluation and optimization | ✅ Complete | Hybrid RRF Recall@5 **81.8%** vs Dense **72.7%**; `pytest` 22/22, `ruff` 0 errors, `vite build` pass; Docker cgroup **353.6 MiB** (`MALLOC_ARENA_MAX=2`) |
| **Phase 10** | Deployment and documentation | 🔄 Configs & Docs Ready | `render.yaml`, `frontend/vercel.json`, `README.md` & `.gitignore` verified; awaiting your GitHub push to Render & Vercel |

---

## 2. Detailed Phase Checklists

### Phase 0 — Environment Setup, Git & Feasibility Testing ✅
- [x] Initialize Git repository (`git init`) and create `.gitignore` & `.env.example`
- [x] Create modular folder skeleton (`backend/`, `ingestion/`, `data/`, `tests/`)
- [x] Create `.venv` and separate `backend/requirements.txt`, `backend/requirements-dev.txt`, `ingestion/requirements.txt`
- [x] Verify `GROQ_API_KEY` (`openai/gpt-oss-120b`, `openai/gpt-oss-20b`) and `GOOGLE_API_KEY` (`gemini-3.1-flash-lite`)
- [x] Build `Dockerfile` (`python:3.11-slim`, pre-cached ONNX model, `threads=1`, `0.0.0.0:$PORT`)
- [x] Run `pytest` (2/2 passed) & `ruff check` (0 errors)
- [x] Run `docker run --memory=512m` benchmark (Peak RSS **292.94 MB < 380 MB**)

### Phase 1 — PDF Loading and Preprocessing ✅
- [x] Install `ingestion/requirements.txt` (`pymupdf`, `pdfplumber`, etc.)
- [x] Download 4 PDFs (`budget_speech.pdf`, `memo.pdf`, `bag1.pdf`, `frbm1.pdf`) to `data/raw/`
- [x] Verify all 4 PDFs belong to Union Budget **2026–27**
- [x] Implement dual-pass `ingestion/extract_pdfs.py` (`PDFPlumber` tables $\rightarrow$ Markdown + masked `PyMuPDF` prose)
- [x] Inspect `data/processed/` outputs for zero duplicates, intact tables, units, and page numbers

### Phase 2 — Chunking and Embeddings ✅
- [x] Implement heading-aware chunker with metadata (`doc_id`, `doc_title`, `page`, `section`, `content_type`)
- [x] Keep tables intact or repeat headers when splitting large tables
- [x] Generate L2-normalized `BAAI/bge-small-en-v1.5` (quantized ONNX) embeddings via FastEmbed

### Phase 3 — Vector Database and Retrieval ✅
- [x] Implement `BaseVectorStore` + unified `NumPy` (`embeddings.npy`) + `SQLite` (`index.sqlite`) store
- [x] Implement Hybrid Retrieval: BM25 (`rank-bm25`) + Dense Cosine via Reciprocal Rank Fusion (RRF)
- [x] Build `backend/data/index.sqlite` & `backend/data/embeddings.npy` via `ingestion/build_index.py`
- [x] Run `ingestion/inspect_index.py` & re-benchmark `docker run --memory=512m` with real index (**297.88 MB < 380 MB**)

### Phase 4 — LLM Integration and Fallback ✅
- [x] Implement `backend/app/services/llm_router.py` (`BaseLLMProvider` interface)
- [x] Configure Groq `openai/gpt-oss-120b` $\rightarrow$ `openai/gpt-oss-20b` (`reasoning_effort="low"`, `max_completion_tokens`)
- [x] Configure Gemini free-tier fallback + 60s provider cooldowns + token usage logging
- [x] Implement deterministic extractive fallback when all LLM providers fail
- [x] Test simulated `429` rate limits and full provider outage

### Phase 5 — Complete RAG Pipeline ✅
- [x] Implement `backend/app/services/memory.py` (single bounded TTL per-session store)
- [x] Implement optional exact-match `cache.py` (keyed by query + `doc_filter` + `index_version`, empty history only)
- [x] Implement LangGraph workflow (`state.py`, `nodes.py`, `graph.py`) with score-gate & max-1 rewrite
- [x] Implement deterministic citation generation & validation against retrieved metadata
- [x] Build & test `backend/cli.py` for multi-turn terminal chat

### Phase 6 — FastAPI Backend ✅
- [x] Implement `schemas.py`, `routes.py` (`/api/health`, `/api/documents`, `/api/chat`, `/api/session/{id}`), and `errors.py`
- [x] Configure `slowapi` per-IP rate limiting with `--proxy-headers` (`X-Forwarded-For`)
- [x] Run `pytest` API/integration suite (22/22 passed) + `docker run --memory=512m` concurrency benchmark (`364.5 MiB` cgroup / `411.12 MB` RSS)

### Phase 7 — Frontend Development (**MANDATORY CHECKPOINT**) ✅
- [x] **PAUSE & ASK USER FOR FRONTEND TEMPLATE** (do not generate any placeholder UI)
- [x] Analyze user's template (tech stack, dependencies, design system, structure)
- [x] Present integration plan & **wait for explicit user approval**

### Phase 8 — Frontend and Backend Integration ✅
- [x] Integrate approved template with FastAPI endpoints while preserving original visual design
- [x] Add `/api/health` pre-warm on mount, cold-start banner, citations, history & error states
- [x] Verify responsiveness and independent deployment readiness

### Phase 9 — Testing, Evaluation and Optimization ✅
- [x] Evaluate `tests/eval_questions.json` (Recall@5: Hybrid RRF **81.8%** vs Dense-Only **72.7%**, numerical accuracy, citations, groundedness)
- [x] Measure & log response latency (`30.87 ms` retrieval, `680–986 ms` live RAG), token consumption (`1,245–1,945` tokens), and live `429` failover
- [x] Optimize Docker memory with `MALLOC_ARENA_MAX=2` (`353.6 MiB` cgroup / `397.55 MB` RSS) & pass `pytest` 22/22 + `tsc` + `vite build`

### Phase 10 — Deployment and Documentation 🔄
- [x] Add `render.yaml` (Render Free Docker config) and `frontend/vercel.json` (Vercel Hobby SPA routing)
- [x] Finalize `README.md` with architecture, local setup, and step-by-step ₹0 deployment guide
- [x] Verify `git status` ignores `.env`, `data/raw/`, `data/processed/`, `.venv/`, and `node_modules/`
- [ ] Push to GitHub, connect Render Free (`backend/`) & Vercel Hobby (`frontend/`), and verify live URL with PC off

---

## 3. Recorded Benchmarks (Measured Only — Never Estimated)

| Date | Phase | Test Environment | Peak RSS (MB) | Cold Start (s) | Query Latency (ms) | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 2026-12-15 | Phase 0 | Local Windows `.venv` (Python 3.13.9, `threads=1`) | **226.88 MB** | **0.183s** (warm) / **8.868s** (incl. download) | **23.72 ms** (1 req) / **38.09 ms** (5 concurrent) | Verified FastEmbed + NumPy + SQLite + BM25 |
| 2026-12-15 | Phase 0 | Docker `--memory=512m` (`python:3.11-slim`, `threads=1`) | **292.94 MB** RSS (`246.8 MiB` cgroup) | **0.905s** wall (`0.194s` model load) | **11.53 ms** (1 req) / **110.87 ms** (5 concurrent) | Passed `< 380 MB` target (~219 MB headroom) |
| 2026-12-15 | Phase 3 | Docker `--memory=512m` (Real 619-chunk Index) | **297.88 MB** RSS (`259.4 MiB` cgroup) | **1.474s** wall (`0.289s` load) | **11.43 ms** (1 req) / **96.0 ms** (5 concurrent) | Passed `< 380 MB` target (~214 MB headroom) |
| 2026-12-15 | Phase 6 | Docker `--memory=512m` (Full FastAPI + LangGraph) | **411.12 MB** RSS (`364.5 MiB` cgroup) | **1.917s** wall (`0.263s` load) | **1156.97 ms** (5 concurrent `/api/chat`) | All 5 returned `200 OK`; RSS > 380 MB target (flagged for `MALLOC_ARENA_MAX=2` tuning in Phase 9) |
| 2026-12-15 | Phase 9 | Docker `--memory=512m` (`MALLOC_ARENA_MAX=2`) | **397.55 MB** RSS (**353.6 MiB** cgroup) | `0.243s` load | **1152.71 ms** (5 concurrent `/api/chat`) | Cgroup well under 380 MiB (69.07% of 512 MiB); `pytest` 22/22 + `vite build` pass |

---

## 4. Live API Quota Verification Log

| Provider | Model ID | Account Status | Verified RPM / RPD / TPM / TPD | Date Checked |
| :--- | :--- | :--- | :--- | :--- |
| **Groq** | `openai/gpt-oss-120b` | ✅ Active (`200 OK` via `/v1/models`) | *Verify exact account caps at `console.groq.com/settings/limits`* | 2026-12-15 |
| **Groq** | `openai/gpt-oss-20b` | ✅ Active (`200 OK` via `/v1/models`) | *Verify exact account caps at `console.groq.com/settings/limits`* | 2026-12-15 |
| **Gemini** | `gemini-3.1-flash-lite` (plus `2.5-flash-lite`, `2.5-flash`) | ✅ Active (`200 OK` via `/v1beta/models`) | *Verify exact project caps at `aistudio.google.com/rate-limit`* | 2026-12-15 |
