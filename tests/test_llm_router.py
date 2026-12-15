"""Phase 4 tests for LLMRouter failover, cooldowns, and extractive fallback."""

import pytest
from app.services.llm_router import (
    AllProvidersUnavailableError,
    BaseLLMProvider,
    LLMResponse,
    LLMRouter,
    build_extractive_fallback,
)
from app.services.vectorstore import RetrievedChunk
from langchain_core.messages import HumanMessage


class _FakeProvider(BaseLLMProvider):
    def __init__(self, provider_name: str, model_id: str, should_fail: bool = False) -> None:
        self.provider_name = provider_name
        self.model_id = model_id
        self.should_fail = should_fail
        self.calls = 0

    def generate(self, messages: list[HumanMessage]) -> LLMResponse:
        self.calls += 1
        if self.should_fail:
            raise RuntimeError("429 Too Many Requests")
        return LLMResponse(
            content=f"Answer from {self.model_id}",
            provider=self.provider_name,
            model=self.model_id,
            input_tokens=120,
            output_tokens=45,
            total_tokens=165,
        )


def test_primary_success_without_fallback():
    p1 = _FakeProvider("groq", "openai/gpt-oss-120b")
    p2 = _FakeProvider("groq", "openai/gpt-oss-20b")
    router = LLMRouter([p1, p2], cooldown_seconds=60.0)

    resp = router.generate([HumanMessage(content="Hi")])
    assert resp.model == "openai/gpt-oss-120b"
    assert resp.fallback_used is False
    assert resp.total_tokens == 165
    assert p2.calls == 0


def test_429_failover_and_cooldown_skips_failed_primary():
    p1 = _FakeProvider("groq", "openai/gpt-oss-120b", should_fail=True)
    p2 = _FakeProvider("groq", "openai/gpt-oss-20b")
    p3 = _FakeProvider("gemini", "gemini-3.1-flash-lite")
    router = LLMRouter([p1, p2, p3], cooldown_seconds=60.0)

    resp1 = router.generate([HumanMessage(content="Q1")])
    assert resp1.model == "openai/gpt-oss-20b"
    assert resp1.fallback_used is True

    # Second call should skip p1 while in cooldown
    resp2 = router.generate([HumanMessage(content="Q2")])
    assert resp2.model == "openai/gpt-oss-20b"
    assert p1.calls == 1


def test_falls_back_to_gemini_and_extractive_on_total_outage():
    p1 = _FakeProvider("groq", "openai/gpt-oss-120b", should_fail=True)
    p2 = _FakeProvider("groq", "openai/gpt-oss-20b", should_fail=True)
    p3 = _FakeProvider("gemini", "gemini-3.1-flash-lite")
    router = LLMRouter([p1, p2, p3], cooldown_seconds=60.0)

    resp = router.generate([HumanMessage(content="Q1")])
    assert resp.provider == "gemini"
    assert resp.fallback_used is True

    p3.should_fail = True
    with pytest.raises(AllProvidersUnavailableError):
        router.generate([HumanMessage(content="Q2")])

    chunks = [
        RetrievedChunk(
            chunk_id=1,
            doc_id="budget_at_a_glance",
            doc_title="Budget at a Glance 2026-27",
            source_file="bag1.pdf",
            page=3,
            section="BUDGET AT A GLANCE",
            content_type="text",
            text="Fiscal Deficit in BE 2026-27 is 4.3% of GDP.",
            dense_score=0.82,
            bm25_score=14.0,
            rrf_score=0.032,
        )
    ]
    fallback_text = build_extractive_fallback(chunks)
    assert "Budget at a Glance 2026-27" in fallback_text
    assert "Page 3" in fallback_text
