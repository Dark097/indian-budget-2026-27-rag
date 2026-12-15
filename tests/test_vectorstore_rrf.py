"""Phase 3 tests for unified NumPy+SQLite store and Hybrid BM25+Dense RRF."""

from app.services.embeddings import embed_query
from app.services.vectorstore import get_vector_store


def test_list_documents_returns_all_four_sources():
    store = get_vector_store()
    docs = {d["doc_id"]: d for d in store.list_documents()}
    assert set(docs.keys()) == {
        "budget_speech",
        "tax_memo",
        "budget_at_a_glance",
        "fiscal_policy",
    }
    assert sum(d["chunk_count"] for d in docs.values()) == len(store.chunks)


def test_hybrid_rrf_and_doc_filter():
    store = get_vector_store()
    q = "Section 115BAC income tax"
    q_vec = embed_query(q)

    hits = store.search_hybrid(q, q_vec, top_k=5)
    assert len(hits) == 5
    assert hits[0].rrf_score >= hits[1].rrf_score
    assert any("115BAC" in h.text for h in hits)

    filtered = store.search_hybrid(q, q_vec, top_k=3, doc_filter="tax_memo")
    assert len(filtered) == 3
    assert all(h.doc_id == "tax_memo" for h in filtered)


def test_dense_search_works():
    store = get_vector_store()
    q_vec = embed_query("capital expenditure 2026-27")
    hits = store.search_dense(q_vec, top_k=3)
    assert len(hits) == 3
    assert hits[0].dense_score >= hits[1].dense_score
