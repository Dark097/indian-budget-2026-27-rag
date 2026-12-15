"""Modular LLM router with Groq -> Gemini failover, cooldowns, and extractive fallback."""

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from functools import lru_cache

from langchain_core.messages import BaseMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq

from app.config import get_settings
from app.logging_config import setup_logging
from app.services.vectorstore import RetrievedChunk

logger = setup_logging()


class AllProvidersUnavailableError(RuntimeError):
    """Raised when every configured LLM provider fails or is in cooldown."""


@dataclass(frozen=True)
class LLMResponse:
    """Standardized LLM output with provider attribution and token usage."""

    content: str
    provider: str
    model: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    fallback_used: bool = False


class BaseLLMProvider(ABC):
    """Swappable LLM provider interface."""

    provider_name: str
    model_id: str

    @abstractmethod
    def generate(self, messages: list[BaseMessage]) -> LLMResponse:
        """Invoke the underlying chat model and return standardized LLMResponse."""


def _extract_tokens(usage: dict | None) -> tuple[int, int, int]:
    if not isinstance(usage, dict):
        return 0, 0, 0
    in_tok = int(usage.get("input_tokens", 0) or 0)
    out_tok = int(usage.get("output_tokens", 0) or 0)
    tot_tok = int(usage.get("total_tokens", in_tok + out_tok) or 0)
    return in_tok, out_tok, tot_tok


class GroqProvider(BaseLLMProvider):
    """Groq Cloud provider using ChatGroq with low reasoning effort."""

    def __init__(
        self,
        api_key: str,
        model_id: str,
        temperature: float = 0.1,
        max_tokens: int = 1024,
        reasoning_effort: str = "low",
    ) -> None:
        self.provider_name = "groq"
        self.model_id = model_id
        self._client = ChatGroq(
            api_key=api_key,
            model=model_id,
            temperature=temperature,
            max_tokens=max_tokens,
            reasoning_effort=reasoning_effort,
            timeout=20.0,
            max_retries=0,
        )

    def generate(self, messages: list[BaseMessage]) -> LLMResponse:
        msg = self._client.invoke(messages)
        in_tok, out_tok, tot_tok = _extract_tokens(getattr(msg, "usage_metadata", None))
        return LLMResponse(
            content=str(msg.content).strip(),
            provider=self.provider_name,
            model=self.model_id,
            input_tokens=in_tok,
            output_tokens=out_tok,
            total_tokens=tot_tok,
        )


class GeminiProvider(BaseLLMProvider):
    """Google AI Studio Gemini free-tier fallback provider."""

    def __init__(
        self,
        api_key: str,
        model_id: str,
        temperature: float = 0.1,
        max_tokens: int = 1024,
    ) -> None:
        self.provider_name = "gemini"
        self.model_id = model_id
        self._client = ChatGoogleGenerativeAI(
            google_api_key=api_key,
            model=model_id,
            temperature=temperature,
            max_output_tokens=max_tokens,
            timeout=25.0,
            max_retries=0,
        )

    def generate(self, messages: list[BaseMessage]) -> LLMResponse:
        msg = self._client.invoke(messages)
        content = msg.content
        if isinstance(content, list):
            content = "".join(
                part.get("text", "") if isinstance(part, dict) else str(part)
                for part in content
            )
        in_tok, out_tok, tot_tok = _extract_tokens(getattr(msg, "usage_metadata", None))
        return LLMResponse(
            content=str(content).strip(),
            provider=self.provider_name,
            model=self.model_id,
            input_tokens=in_tok,
            output_tokens=out_tok,
            total_tokens=tot_tok,
        )


class LLMRouter:
    """Routes requests across ordered providers with automatic cooldowns."""

    def __init__(
        self,
        providers: list[BaseLLMProvider],
        cooldown_seconds: float = 60.0,
    ) -> None:
        self.providers = providers
        self.cooldown_seconds = cooldown_seconds
        self._cooldown_until: dict[str, float] = {}

    def _provider_key(self, provider: BaseLLMProvider) -> str:
        return f"{provider.provider_name}:{provider.model_id}"

    def is_cooling_down(self, provider: BaseLLMProvider) -> bool:
        return time.monotonic() < self._cooldown_until.get(self._provider_key(provider), 0.0)

    def generate(self, messages: list[BaseMessage]) -> LLMResponse:
        if not self.providers:
            raise AllProvidersUnavailableError("No LLM providers configured.")

        last_error: Exception | None = None
        for idx, provider in enumerate(self.providers):
            key = self._provider_key(provider)
            if self.is_cooling_down(provider):
                logger.warning("Skipping provider in cooldown: %s", key)
                continue

            try:
                resp = provider.generate(messages)
                fallback_used = idx > 0
                logger.info(
                    "LLM success | provider=%s model=%s in_tok=%d out_tok=%d total_tok=%d fallback=%s",
                    resp.provider,
                    resp.model,
                    resp.input_tokens,
                    resp.output_tokens,
                    resp.total_tokens,
                    fallback_used,
                )
                return LLMResponse(
                    content=resp.content,
                    provider=resp.provider,
                    model=resp.model,
                    input_tokens=resp.input_tokens,
                    output_tokens=resp.output_tokens,
                    total_tokens=resp.total_tokens,
                    fallback_used=fallback_used,
                )
            except Exception as exc:  # noqa: BLE001 - intentional provider boundary failover
                last_error = exc
                self._cooldown_until[key] = time.monotonic() + self.cooldown_seconds
                logger.warning(
                    "LLM failed, entering %ss cooldown | provider=%s error=%s",
                    self.cooldown_seconds,
                    key,
                    type(exc).__name__,
                )

        raise AllProvidersUnavailableError(
            f"All LLM providers failed or are cooling down. Last error: {type(last_error).__name__ if last_error else 'None'}"
        )


def build_extractive_fallback(chunks: list[RetrievedChunk], max_items: int = 3) -> str:
    """Return a clean, grounded excerpt summary when all LLM providers are unavailable."""
    if not chunks:
        return (
            "Our AI summary service is temporarily unavailable, and no matching passages "
            "were found in the Budget 2026-27 documents for your query."
        )

    lines = [
        (
            "Our AI summary service is temporarily busy. Here are the most relevant official "
            "passages from the Union Budget 2026-27 documents:\n"
        )
    ]
    for idx, chunk in enumerate(chunks[:max_items], start=1):
        snippet = " ".join(chunk.text.split())[:420]
        lines.append(f"{idx}. **{chunk.doc_title}** (Page {chunk.page}, Section: {chunk.section})\n   {snippet}")
    return "\n\n".join(lines)


@lru_cache(maxsize=1)
def get_llm_router() -> LLMRouter:
    """Build the default Groq Primary -> Groq Secondary -> Gemini Fallback router."""
    settings = get_settings()
    providers: list[BaseLLMProvider] = []

    if settings.groq_api_key and not settings.groq_api_key.startswith("your_"):
        providers.append(
            GroqProvider(
                api_key=settings.groq_api_key,
                model_id=settings.groq_primary_model,
                temperature=settings.llm_temperature,
                max_tokens=settings.llm_max_completion_tokens,
                reasoning_effort=settings.llm_reasoning_effort,
            )
        )
        providers.append(
            GroqProvider(
                api_key=settings.groq_api_key,
                model_id=settings.groq_secondary_model,
                temperature=settings.llm_temperature,
                max_tokens=settings.llm_max_completion_tokens,
                reasoning_effort=settings.llm_reasoning_effort,
            )
        )

    if settings.google_api_key and not settings.google_api_key.startswith("your_"):
        providers.append(
            GeminiProvider(
                api_key=settings.google_api_key,
                model_id=settings.gemini_fallback_model,
                temperature=settings.llm_temperature,
                max_tokens=settings.llm_max_completion_tokens,
            )
        )

    return LLMRouter(providers=providers)
