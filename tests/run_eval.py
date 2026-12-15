"""Phase 9 evaluation: Recall@5 (Dense vs Hybrid RRF), citations, accuracy, latency & tokens."""

import json
import sys
import time
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_ROOT))

from app.rag.graph import run_rag_query
from app.services.embeddings import embed_query
from app.services.vectorstore import RetrievedChunk, get_vector_store

EVAL_PATH = Path(__file__).resolve().parent / "eval_questions.json"


def _hits_expected(chunks: list[RetrievedChunk], item: dict) -> bool:
    keywords = [kw.lower() for kw in item["expected_keywords"]]
    for chunk in chunks:
        text_low = chunk.text.lower()
        if any(kw in text_low for kw in keywords):
            return True
    return False


def main() -> int:
    dataset = json.loads(EVAL_PATH.read_text(encoding="utf-8"))
    store = get_vector_store()
    in_scope = [q for q in dataset if q["in_scope"]]

    dense_hits = 0
    hybrid_hits = 0
    retrieval_times_ms: list[float] = []

    for item in in_scope:
        q = item["question"]
        t0 = time.perf_counter()
        q_vec = embed_query(q)
        dense_res = store.search_dense(q_vec, top_k=5)
        hybrid_res = store.search_hybrid(q, q_vec, top_k=5)
        retrieval_times_ms.append((time.perf_counter() - t0) * 1000)

        d_ok = _hits_expected(dense_res, item)
        h_ok = _hits_expected(hybrid_res, item)
        dense_hits += int(d_ok)
        hybrid_hits += int(h_ok)
        print(f"[{item['id']}] dense={d_ok} hybrid={h_ok} | {q}")

    n = len(in_scope)
    print(f"\n=== RECALL@5 SUMMARY ({n} in-scope questions) ===")
    print(f"Dense-Only Recall@5 : {dense_hits}/{n} ({round(dense_hits / n * 100, 1)}%)")
    print(f"Hybrid RRF Recall@5 : {hybrid_hits}/{n} ({round(hybrid_hits / n * 100, 1)}%)")
    print(f"Avg Retrieval+Embed : {round(sum(retrieval_times_ms) / n, 2)} ms")

    # End-to-end live RAG check on 4 representative queries (incl. 1 out-of-scope)
    live_sample = [dataset[0], dataset[1], dataset[3], dataset[-1]]
    print("\n=== END-TO-END LIVE RAG SAMPLE (4 queries) ===")
    for item in live_sample:
        t0 = time.perf_counter()
        res = run_rag_query(session_id=f"eval-{item['id']}", question=item["question"])
        lat_ms = round((time.perf_counter() - t0) * 1000, 1)
        ans_low = res["answer"].lower()
        if item["in_scope"]:
            num_ok = any(kw.lower() in ans_low for kw in item["expected_keywords"])
            cit_ok = len(res["citations"]) > 0
        else:
            num_ok = res["status"] == "no_relevant_data"
            cit_ok = len(res["citations"]) == 0
        print(
            f"[{item['id']}] status={res['status']} provider={res['provider']} "
            f"tokens={res['total_tokens']} latency={lat_ms}ms fact_ok={num_ok} cit_ok={cit_ok}"
        )

    return 0


if __name__ == "__main__":
    sys.exit(main())
