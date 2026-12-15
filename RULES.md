# Project Development & Engineering Rules

These rules govern the entire development lifecycle of the **Indian Budget 2026–27 RAG Application**.  
Goal: Build a production-quality, interview-ready project where every architectural and implementation decision is clearly understood.

---

## 1. Phase-by-Phase Workflow & Human-in-the-Loop
- **One Phase at a Time:** Implement strictly one phase at a time from [plan.md](file:///c:/Users/Riju/OneDrive/Documentos/data%20science/projects/GenAI/vibe_coding_2/plan.md).
- **Explicit Approval Required:** Never proceed to the next phase without explicit user approval.
- **Explain Before Coding:** Before writing any code in a phase, explain what will be built, why, and how it fits the architecture.
- **Explain After Each Phase (Interview-Ready):** After each phase, clearly explain important code, design trade-offs, and key concepts so the developer can confidently explain them in technical interviews.
- **Git Commit Suggestion:** After each successfully completed and tested phase, suggest a meaningful, conventional Git commit message.

## 2. Code Quality, Clarity & Architecture
- **Clean & Beginner-Friendly:** Write clean, readable, well-structured code with meaningful variable and function names.
- **No Unnecessary Complexity:** Avoid overengineering, unnecessary abstractions, and extra dependencies.
- **Follow Approved Architecture:** Follow [plan.md](file:///c:/Users/Riju/OneDrive/Documentos/data%20science/projects/GenAI/vibe_coding_2/plan.md) and [decisions.md](file:///c:/Users/Riju/OneDrive/Documentos/data%20science/projects/GenAI/vibe_coding_2/decisions.md). Never silently change architectural decisions.
- **Respect Scope:** Never modify unrelated files.
- **Clean Layer Boundaries:** `api/` $\rightarrow$ `rag/` $\rightarrow$ `services/` $\rightarrow$ `config.py`. Lower layers must never import from upper layers.
- **Embedding Consistency:** Offline indexing and online querying must use the exact same FastEmbed model ID (`BAAI/bge-small-en-v1.5` quantized ONNX) and L2 normalization.

## 3. Testing, Honesty & Progress Tracking
- **Test Before Completing:** Test every phase thoroughly before marking it complete.
- **Verify Claims:** Never claim something works, passes, or meets a target without actually running and observing the test.
- **Honest Reporting:** Report all failed tests, errors, limitations, and unresolved issues honestly and transparently.
- **No Fabricated Benchmarks:** Never report estimated RAM, latency, or quota numbers as verified results. Record only measured outputs.
- **Track Progress & Docs:** Keep [progress.md](file:///c:/Users/Riju/OneDrive/Documentos/data%20science/projects/GenAI/vibe_coding_2/progress.md) and project documentation updated after every phase.

## 4. Zero-Budget, Security & 512 MB RAM Discipline
- **No Paid Services:** Never enable paid plans, credit cards, or auto-billing on Render, Vercel, Groq, or Google AI Studio.
- **Secrets Protection:** Never hardcode API keys (`GROQ_API_KEY`, `GOOGLE_API_KEY`) or credentials. Only `.env.example` may be committed; `.env` must remain gitignored.
- **Safe Error Handling:** Never expose raw stack traces, internal paths, or provider error payloads in FastAPI responses.
- **Proxy-Aware Rate Limiting:** Behind Render's reverse proxy, configure `--proxy-headers` and extract client IPs safely from `X-Forwarded-For` for `slowapi`.
- **512 MB RAM Target:** Keep peak container RSS **< 380 MB** inside `docker run --memory=512m` (single Uvicorn worker `--workers 1`, FastEmbed `threads=1`, `OMP_NUM_THREADS=1`, `ORT_NUM_THREADS=1`).
- **Lean Production Deps:** Heavy offline libraries (`pymupdf`, `pdfplumber`, `pytest`, `ruff`) must never be added to `backend/requirements.txt`.

## 5. RAG Accuracy & Grounding
- **Strict Grounding:** Use low temperature (`0.0–0.1`) and instruct the LLM to answer **only** from retrieved context. State clearly when information is not in the documents.
- **Deterministic Citations:** Generate citation objects from retrieved SQLite metadata—never from LLM-invented page numbers—and validate that cited sources exist in the retrieved set.
- **Context Isolation:** Never share conversation-dependent cached responses across different user sessions.

## 6. Mandatory Frontend Template Integration Rules
- **Before Phase 7:**
  - Keep frontend and backend completely separate; design well-documented, frontend-independent backend APIs.
  - Do **not** independently design, generate, or finalize any frontend UI, temporary interfaces, placeholder designs, default layouts, sample frontend code, framework, dependencies, or folder structure.
  - Continue Phases 0–6 without waiting for the frontend template.
- **Mandatory Phase 7 Checkpoint (Persists Across Context Resets):**
  - When reaching Phase 7, **automatically pause** and explicitly ask the user to provide their frontend template.
  - Do **not** proceed with frontend development until the template is provided.
- **After Receiving the Template:**
  - Present: (1) Template analysis, (2) Proposed integration approach, (3) Recommended folder structure, (4) Required modifications, (5) Missing functionality, (6) Potential compatibility issues, and (7) Suggested improvements.
  - **Wait for explicit user approval** before modifying the template.
  - Preserve the template's original visual identity, typography, colors, spacing, layouts, animations, and interactions; do not redesign or replace it without permission.
  - Integrate with real backend APIs, replace mock data, and ensure responsiveness, accessibility, security, performance, loading/error/cold-start states, citations, conversation history, streaming (if supported), and independent deployment compatibility.
