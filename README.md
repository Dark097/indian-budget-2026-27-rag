# Indian Union Budget 2026–27 RAG Assistant

A modular, zero-budget (₹0) Retrieval-Augmented Generation (RAG) web application grounded in the official **Indian Union Budget 2026–27** documents (*Budget Speech*, *Tax Memorandum*, *Budget at a Glance*, and *FRBM Fiscal Policy Statements*).

---

## Architecture Highlights

- **Offline Ingestion (`ingestion/`):** Dual-pass `PDFPlumber` (Markdown tables) + bounding-box-masked `PyMuPDF` (prose) $\rightarrow$ heading-aware chunking (`619` chunks) $\rightarrow$ quantized ONNX `BAAI/bge-small-en-v1.5` embeddings $\rightarrow$ unified `backend/data/index.sqlite` + `backend/data/embeddings.npy` (`1.56 MB` total).
- **Hybrid Retrieval (`backend/app/services/vectorstore.py`):** Dense cosine similarity (NumPy) + BM25 (`rank-bm25`) combined via **Reciprocal Rank Fusion (RRF)** (`81.8%` Recall@5 vs `72.7%` dense-only on our evaluation set).
- **LangGraph RAG Engine (`backend/app/rag/`):** Zero-LLM score gate, max-1 query rewrite, bounded TTL session memory (`memory.py`), standalone exact-match cache (`cache.py`), and deterministic citations from SQLite metadata.
- **Multi-Provider LLM Failover (`backend/app/services/llm_router.py`):**
  1. **Primary:** Groq `openai/gpt-oss-120b` (`reasoning_effort="low"`)
  2. **Secondary:** Groq `openai/gpt-oss-20b` (`reasoning_effort="low"`)
  3. **Fallback:** Google Gemini (`gemini-3.1-flash-lite`)
  4. **Graceful Degradation:** Grounded extractive PDF excerpts with page citations if all LLMs are unavailable.
- **Zero-Cost Cloud Ready:**
  - **Backend (`backend/`):** FastAPI + Docker tuned for **Render Free (512 MB RAM)** (`353.6 MiB` cgroup under 5 concurrent `/api/chat` requests).
  - **Frontend (`frontend/`):** React 18 + Vite + TypeScript + Tailwind CSS v4 ready for **Vercel Hobby**.

---

## Local Setup

### 1. Backend & Terminal CLI
```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r backend\requirements.txt -r backend\requirements-dev.txt
copy .env.example .env   # Add your GROQ_API_KEY and GOOGLE_API_KEY
```
Run the interactive terminal CLI:
```powershell
.\.venv\Scripts\python.exe backend\cli.py
```
Run the FastAPI server locally:
```powershell
$env:PYTHONPATH="backend"
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

### 2. Frontend
```powershell
cd frontend
copy .env.example .env   # VITE_API_BASE_URL=http://localhost:8000
npm install
npm run dev
```

### 3. Tests & Evaluation
```powershell
$env:PYTHONPATH="backend"
.\.venv\Scripts\pytest.exe -v
.\.venv\Scripts\python.exe tests\run_eval.py
```

---

## Zero-Cost Cloud Deployment (Render Free + Vercel Hobby)

### Step 1: Push to GitHub
Ensure `.env`, `data/raw/`, and `data/processed/` are ignored (handled by `.gitignore`), while `backend/data/index.sqlite` and `backend/data/embeddings.npy` are committed.

### Step 2: Deploy Backend on Render Free
1. Create a new **Web Service** on Render connected to your GitHub repo (or use `render.yaml`).
2. Set **Root Directory:** `backend` | **Runtime:** `Docker` | **Instance Type:** `Free` (no credit card required).
3. Add Environment Variables in Render Dashboard:
   - `GROQ_API_KEY` = your Groq key
   - `GOOGLE_API_KEY` = your Google AI Studio key
   - `ALLOWED_ORIGINS` = `https://your-app.vercel.app` (update after Step 3)
4. Verify `https://<your-render-service>.onrender.com/api/health` returns `200 OK`.

### Step 3: Deploy Frontend on Vercel Hobby
1. Import your GitHub repo in Vercel (**Hobby** plan).
2. Set **Root Directory:** `frontend`.
3. Add Environment Variable:
   - `VITE_API_BASE_URL` = `https://<your-render-service>.onrender.com`
4. Deploy, then copy your live `https://*.vercel.app` URL back into Render's `ALLOWED_ORIGINS` env var.
5. Open your Vercel URL with your personal PC switched off to verify end-to-end!
