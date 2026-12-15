"""Phase 5 unit tests for LangGraph RAG routing, citations, and extractive fallback."""

from unittest.mock import patch

from app.rag.graph import get_rag_graph
from app.services.llm_router import AllProvidersUnavailableError, LLMResponse
from app.services.vectorstore import RetrievedChunk


def _sample_chunk(page: int = 3) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=10,
        doc_id="budget_at_a_glance",
        doc_title="Budget at a Glance 2026-27",
        source_file="bag1.pdf",
        page=page,
        section="BUDGET AT A GLANCE",
        content_type="text",
        text="Fiscal Deficit in BE 2026-27 is 4.3% of GDP.",
        dense_score=0.82,
        bm25_score=14.0,
        rrf_score=0.032,
    )


def test_rag_graph_generates_deterministic_citations():
    graph = get_rag_graph()
    fake_resp = LLMResponse(
        content="The fiscal deficit for BE 2026-27 is 4.3% of GDP [Budget at a Glance 2026-27, p. 3].",
        provider="groq",
        model="openai/gpt-oss-120b",
        input_tokens=200,
        output_tokens=30,
        total_tokens=230,
    )

    with (
        patch("app.rag.nodes.embed_query", return_value=[0.0] * 384),
        patch("app.rag.nodes.get_vector_store") as mock_store,
        patch("app.rag.nodes.get_llm_router") as mock_router,
    ):
        mock_store.return_value.search_hybrid.return_value = [_sample_chunk(page=3)]
        mock_router.return_value.generate.return_value = fake_resp

        out = graph.invoke({"question": "What is the fiscal deficit?", "chat_history": []})

    assert out["status"] == "ok"
    assert out["citations"][0]["page"] == 3
    assert out["citations"][0]["doc_id"] == "budget_at_a_glance"


def test_rag_graph_max_one_rewrite_then_no_relevant_data():
    graph = get_rag_graph()
    weak_chunk = RetrievedChunk(
        chunk_id=1,
        doc_id="budget_speech",
        doc_title="Budget Speech 2026-27",
        source_file="budget_speech.pdf",
        page=1,
        section="Intro",
        content_type="text",
        text="Welcome.",
        dense_score=0.15,
        bm25_score=0.0,
        rrf_score=0.005,
    )
    rewrite_resp = LLMResponse("rewritten query", "groq", "openai/gpt-oss-120b", 10, 5, 15)

    with (
        patch("app.rag.nodes.embed_query", return_value=[0.0] * 384),
        patch("app.rag.nodes.get_vector_store") as mock_store,
        patch("app.rag.nodes.get_llm_router") as mock_router,
    ):
        mock_store.return_value.search_hybrid.return_value = [weak_chunk]
        mock_router.return_value.generate.return_value = rewrite_resp

        out = graph.invoke({"question": "Who won the 2026 IPL?", "chat_history": []})

    assert out["status"] == "no_relevant_data"
    assert out["retry_count"] == 1
    assert out["citations"] == []


def test_rag_graph_extractive_fallback_when_all_llms_down():
    graph = get_rag_graph()
    with (
        patch("app.rag.nodes.embed_query", return_value=[0.0] * 384),
        patch("app.rag.nodes.get_vector_store") as mock_store,
        patch("app.rag.nodes.get_llm_router") as mock_router,
    ):
        mock_store.return_value.search_hybrid.return_value = [_sample_chunk(page=3)]
        mock_router.return_value.generate.side_effect = AllProvidersUnavailableError("Down")

        out = graph.invoke({"question": "Fiscal deficit 2026-27?", "chat_history": []})

    assert out["status"] == "extractive_fallback"
    assert out["fallback_used"] is True
    assert "Budget at a Glance 2026-27" in out["answer"]
