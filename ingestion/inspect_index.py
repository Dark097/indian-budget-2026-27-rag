"""Local sanity check comparing dense-only vs hybrid RRF retrieval."""

import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_ROOT))

from app.services.embeddings import embed_query
from app.services.vectorstore import get_vector_store

SAMPLE_QUERIES = [
    "What is the fiscal deficit target for 2026-27?",
    "Section 115BAC income tax provisions",
    "Total capital expenditure 12,21,821 crore",
]


def main() -> int:
    store = get_vector_store()
    print(f"Index version: {store.meta.get('index_version')} | Chunks: {len(store.chunks)}")
    print("Documents:", [d["doc_id"] for d in store.list_documents()], "\n")

    for q in SAMPLE_QUERIES:
        q_vec = embed_query(q)
        dense = store.search_dense(q_vec, top_k=3)
        hybrid = store.search_hybrid(q, q_vec, top_k=3)
        print(f"QUERY: {q}")
        print("  Dense Top-1 :", dense[0].doc_id, f"p.{dense[0].page}", f"dense={dense[0].dense_score}")
        print("  Hybrid Top-1:", hybrid[0].doc_id, f"p.{hybrid[0].page}", f"rrf={hybrid[0].rrf_score}", f"bm25={hybrid[0].bm25_score}")
        print("  Snippet     :", hybrid[0].text.replace("\n", " ")[:140], "...\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
