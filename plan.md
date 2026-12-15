# Indian Budget 2026–27 RAG Application — Architecture & Implementation Plan

> **Status:** Audit Complete — Documentation Updated (Awaiting explicit approval for Phase 0)  
> **Budget:** ₹0 (Strict zero-budget architecture; no paid services or automatic billing)

---

## 1. Project Goal

Build a modular, production-ready Retrieval-Augmented Generation (RAG) web application for the **Indian Union Budget 2026–27** that:
- Starts as a clean, modular **terminal CLI application** (Phase 3) and scales into a **FastAPI + React/Tailwind web app** (Phases 5–7).
- Runs 24/7 in the cloud with **zero dependency on the developer's personal PC**.
- Proves 512 MB RAM feasibility **first in Phase 0** inside a strict 512 MB Docker container before building application features.
- Uses **NumPy + SQLite** with **Hybrid Retrieval (BM25 + Dense Vector via RRF)** for high numerical/tax-section accuracy at minimal memory overhead.

---

## 2. Data Sources (4 Core PDFs)

| Document | Source URL | Content Type | Parsing Strategy |
| :--- | :--- | :--- | :--- |
| **Budget Speech** | `https://www.indiabudget.gov.in/doc/budget_speech.pdf` | Policy announcements, schemes, narrative | `PyMuPDF` prose extraction |
| **Tax Memorandum** | `https://www.indiabudget.gov.in/doc/memo.pdf` | Direct & indirect tax provisions, rules | `PyMuPDF` + `PDFPlumber` (clause & heading-aware) |
| **Budget at a Glance** | `https://www.indiabudget.gov.in/doc/Budget_at_Glance/bag1.pdf` | Fiscal numbers, receipts, expenditure tables | `PDFPlumber` tables $\rightarrow$ Markdown + masked `PyMuPDF` |
| **Fiscal Policy (FRBM)** | `https://www.indiabudget.gov.in/doc/frbm1.pdf` | Macro outlook, GDP & deficit targets | `PyMuPDF` + `PDFPlumber` |

*(All 4 PDFs will be downloaded locally in Phase 1, verified to be 2026–27, and inspected in `data/processed/` before chunking or indexing.)*

---

## 3. System Architecture

```text
==================================================================================
  STAGE A: OFFLINE INGESTION (Runs Once on Local PC — Never Deployed)
==================================================================================
  4 Budget PDFs
        │
        ├──► PDFPlumber (Tables -> Markdown with headers, units & page refs)
        └──► PyMuPDF    (Prose outside table bounding boxes, zero duplicates)
                │
                ▼
     Human Inspection (data/processed/)
                │
                ▼
     Heading-Aware Chunker + Metadata (doc_id, doc_title, page, section, type)
                │
                ▼
     FastEmbed (BAAI/bge-small-en-v1.5, Quantized ONNX, L2-normalized, threads=1)
                │
                ▼
     Unified Index: backend/data/index.sqlite + backend/data/embeddings.npy

==================================================================================
  STAGE B: ONLINE SERVING (₹0 Cloud — Works 24/7 with PC Off)
==================================================================================
  [User Browser]
        │  HTTPS (React + Vite + Tailwind UI on Vercel Hobby)
        │  - Pre-warms backend via GET /api/health on mount; shows cold-start banner
        │  - Generates & sends UUID session_id for isolated conversation history
        ▼
  [Render Free Web Service (512 MB RAM, 0.1 CPU, Docker, 0.0.0.0:$PORT)]
        │  (Portable to Koyeb Free via standard Dockerfile + ENV vars)
        ├──► 1. Security & Abuse Guard:
        │       CORS lock + Input cap (500 chars) + slowapi IP rate limit (X-Forwarded-For)
        │
        ├──► 2. Bounded Session Memory (memory.py — single memory system):
        │       Isolated per session_id, bounded turns & TTL (limits tuned in benchmarks)
        │
        ├──► 3. Exact-Match Cache (Optional, Standalone Queries Only):
        │       Keyed by (normalized_query, doc_filter, index_version) ONLY when history is empty
        │
        ├──► 4. Hybrid Retrieval (vectorstore.py — NumPy + SQLite + BM25 + RRF):
        │       - Dense: L2-normalized cosine similarity via NumPy matrix dot product
        │       - Sparse: BM25 exact keyword/section/number match (rank-bm25)
        │       - Fusion: Reciprocal Rank Fusion (RRF) -> top k chunks + metadata
        │
        ├──► 5. LangGraph Workflow (rag/graph.py):
        │       Contextualize (if history exists) -> Retrieve (Hybrid RRF)
        │       -> Score Gate (0 LLM calls) -> Conditional 1x Rewrite -> Grounded Generate
        │
        └──► 6. Modular LLM Router (llm_router.py):
                [Primary]   Groq: openai/gpt-oss-120b  (reasoning_effort="low")
                   │ (on 429 / 5xx / timeout -> 60s cooldown)
                   ▼
                [Secondary] Groq: openai/gpt-oss-20b   (reasoning_effort="low")
                   │ (on 429 / 5xx / timeout -> 60s cooldown)
                   ▼
                [Fallback]  Gemini Free-Tier Model     (Env: GOOGLE_API_KEY)
                   │ (if all LLMs exhausted/down)
                   ▼
                [Graceful]  Extractive Fallback (Top 3 validated PDF excerpts + citations)
```

---

## 4. Finalized Technology Stack

| Layer | Final Choice | Notes |
| :--- | :--- | :--- |
| **Frontend** | **Deferred until Phase 7** (User-provided template) on **Vercel Hobby** | Framework, deps & folder structure finalized only after analyzing user's template. |
| **Backend** | FastAPI + Uvicorn (`--workers 1 --proxy-headers`) on **Render Free** | Dynamic `$PORT` binding; Dockerized for portability to Koyeb Free. |
| **Orchestration** | LangGraph + LangChain Core | Pure state machine; uses `memory.py` (no redundant `MemorySaver`). |
| **Vector & Text Store** | **NumPy (`embeddings.npy`) + SQLite (`index.sqlite`)** | Single unified store for dev & prod behind a modular `BaseVectorStore` interface. |
| **Retrieval** | **Hybrid: BM25 (`rank-bm25`) + Dense Cosine (NumPy) via RRF** | Captures both semantic intent and exact tax sections/figures. |
| **Embeddings** | **FastEmbed (`BAAI/bge-small-en-v1.5`, Quantized ONNX)** | `threads=1`, `OMP_NUM_THREADS=1`; identical model for index & query. |
| **LLM Router** | Groq (`gpt-oss-120b` $\rightarrow$ `gpt-oss-20b`, `reasoning_effort="low"`) $\rightarrow$ Gemini Free Tier | Live account quotas & model IDs verified in Phase 0; usage logged. |
| **PDF Parsing (Local)** | `PyMuPDF` + `PDFPlumber` (Ingestion only) | Excluded from `backend/requirements.txt`. |
| **Python Env** | Standard `venv` + `pip` with pinned dependencies | Separate `ingestion/requirements.txt`, `backend/requirements.txt`, `backend/requirements-dev.txt`. |

---

## 5. Project Folder & File Structure

```text
indian-budget-rag/
├── .gitignore                        # Ignores venv, .env, raw PDFs, caches, node_modules
├── .env.example                      # Safe template of all required backend env vars
├── plan.md                           # Architecture & phase-wise implementation plan
├── progress.md                       # Live phase/task tracking & benchmark log
├── decisions.md                      # Architectural Decision Records (ADRs)
├── RULES.md                          # Project-specific engineering & safety rules
├── README.md                         # Project overview, setup & deployment guide
│
├── ingestion/                        # OFFLINE ONLY (never deployed to Render)
│   ├── requirements.txt              # PyMuPDF, pdfplumber, fastembed, numpy, requests
│   ├── download_pdfs.py              # Downloads the 4 PDFs & verifies 2026-27 year
│   ├── extract_pdfs.py               # Dual-pass PyMuPDF + PDFPlumber -> data/processed/
│   ├── build_index.py                # Heading-aware chunker + FastEmbed -> backend/data/
│   └── inspect_index.py              # Local hybrid retrieval & memory sanity check
│
├── data/                             # LOCAL ONLY (gitignored)
│   ├── raw/                          # Downloaded PDFs
│   └── processed/                    # Extracted Markdown/JSON pages for inspection
│
├── backend/                          # DEPLOYABLE UNIT 1: Render Free
│   ├── Dockerfile                    # Slim Python 3.11; binds 0.0.0.0:$PORT; packages data/
│   ├── .dockerignore                 # Excludes tests, __pycache__, .env, local logs
│   ├── requirements.txt              # Lean PRODUCTION-ONLY pinned deps
│   ├── requirements-dev.txt          # Dev/test deps (pytest, httpx, ruff)
│   ├── cli.py                        # Terminal chat interface (Phase 3)
│   ├── data/                         # Prebuilt unified index (committed once finalized)
│   │   ├── index.sqlite              # Chunks, metadata, index_version
│   │   └── embeddings.npy            # L2-normalized float32 embeddings matrix
│   └── app/
│       ├── __init__.py
│       ├── config.py                 # Pydantic Settings: env vars, model IDs, limits
│       ├── logging_config.py         # Structured logging (masks keys, tracks tokens/RAM)
│       ├── main.py                   # FastAPI app, lifespan warmup, CORS, slowapi
│       ├── services/
│       │   ├── __init__.py
│       │   ├── embeddings.py         # Singleton FastEmbed ONNX (threads=1)
│       │   ├── vectorstore.py        # BaseVectorStore + NumPy/SQLite + BM25 RRF retriever
│       │   ├── llm_router.py         # Provider interface + Groq/Gemini failover + usage logs
│       │   ├── cache.py              # Optional exact-match cache (standalone queries only)
│       │   └── memory.py             # Single bounded TTL per-session memory manager
│       ├── rag/
│       │   ├── __init__.py
│       │   ├── state.py              # RAGState TypedDict
│       │   ├── nodes.py              # Contextualize, hybrid retrieve, score-gate, rewrite, generate
│       │   └── graph.py              # Compiles LangGraph workflow
│       └── api/
│           ├── __init__.py
│           ├── schemas.py            # Pydantic request/response contracts
│           ├── routes.py             # /api/health, /api/documents, /api/chat, /api/session/{id}
│           └── errors.py             # Global exception handlers (no raw tracebacks)
│
├── frontend/                         # DEPLOYABLE UNIT 2: Deferred until Phase 7 Checkpoint
│   └── (To be structured & finalized ONLY after analyzing user-provided template)
│
└── tests/
    ├── conftest.py
    ├── test_llm_router.py
    ├── test_memory_and_cache.py
    ├── test_vectorstore_rrf.py
    ├── test_rag_graph.py
    ├── test_api.py
    └── eval_questions.json           # Representative Budget 2026-27 evaluation dataset
```

---

## 6. Revised Phase-Wise Implementation Roadmap

- **Phase 0 — Environment Setup, Git & 512 MB Feasibility Testing:**
  - Initialize Git, `.gitignore`, `.env.example`, modular folder structure, `venv`, and pinned `requirements*.txt`.
  - Verify live `GROQ_API_KEY` and `GOOGLE_API_KEY` model availability and account-specific rate limits.
  - Build a minimal FastAPI + FastEmbed (`threads=1`) + NumPy/SQLite + `rank-bm25` feasibility spike inside `docker run --memory=512m` and measure startup time, embedding latency, concurrent handling, and peak RSS memory (**target: < 380 MB**).
- **Phase 1 — PDF Loading and Preprocessing:**
  - Download the 4 Budget PDFs, verify 2026–27 year, run dual-pass `PyMuPDF` + `PDFPlumber` extraction to `data/processed/`, and inspect tables, units, and page numbers.
- **Phase 2 — Chunking and Embeddings:**
  - Implement heading-aware chunking with rich metadata (`doc_id`, `doc_title`, `page`, `section`, `content_type`) and generate L2-normalized FastEmbed ONNX (`BAAI/bge-small-en-v1.5`) embeddings.
- **Phase 3 — Vector Database and Retrieval:**
  - Build unified `backend/data/index.sqlite` + `backend/data/embeddings.npy` behind `BaseVectorStore`, implement BM25 + dense cosine Reciprocal Rank Fusion (RRF), and re-benchmark 512 MB Docker RAM with the actual index (**< 380 MB**).
- **Phase 4 — LLM Integration and Fallback:**
  - Implement `llm_router.py` (Groq `openai/gpt-oss-120b` $\rightarrow$ `openai/gpt-oss-20b` with `reasoning_effort="low"`, Gemini fallback, 60s cooldowns, usage tracking, and deterministic extractive fallback). Test simulated `429` and provider failures.
- **Phase 5 — Complete RAG Pipeline:**
  - Implement `memory.py` (single bounded TTL memory), optional exact-match `cache.py` (standalone queries only), LangGraph workflow (`state.py`, `nodes.py`, `graph.py`), deterministic citation validation, and `cli.py` for end-to-end terminal testing.
- **Phase 6 — FastAPI Backend:**
  - Build `/api/health`, `/api/documents`, `/api/chat`, `/api/session/{id}`, `slowapi` with trusted `X-Forwarded-For`, dynamic `0.0.0.0:$PORT` binding, safe error masking, and final 512 MB Docker concurrency test.
- **Phase 7 — Frontend Development (MANDATORY TEMPLATE CHECKPOINT):**
  - **STOP & PAUSE:** Automatically pause upon reaching Phase 7 and explicitly ask the user to provide their frontend template. Do NOT generate temporary UI, placeholder layouts, or sample frontend code.
  - Once the template is provided: analyze its tech stack, dependencies, structure, and design system; present template analysis, proposed integration approach, recommended folder structure, required modifications, missing functionality, compatibility issues, and suggested improvements; **wait for explicit approval** before modifying any template files.
- **Phase 8 — Frontend and Backend Integration:**
  - Integrate the approved frontend template with real FastAPI endpoints while preserving its original visual identity, typography, colors, spacing, layouts, animations, and interactions.
  - Add `/api/health` pre-warm, cold-start feedback, loading/error states, conversation history, citations, streaming (if supported), responsiveness, and independent deployment compatibility.
- **Phase 9 — Testing, Evaluation and Optimization:**
  - Run full `pytest` suite and evaluate `tests/eval_questions.json` for **Recall@K**, **hybrid vs. dense-only retrieval**, **citation correctness**, **numerical accuracy**, **answer groundedness**, **response latency**, **token consumption**, and **peak memory usage**. Tune accordingly.
- **Phase 10 — Deployment and Documentation:**
  - Deploy `backend/` to Render Free (with manual env vars; no card/paid billing) and `frontend/` to Vercel Hobby; verify public URL with personal PC off; finalize `README.md` and `progress.md`.
