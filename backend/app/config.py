"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Centralized settings for the RAG backend."""

    app_env: str = "development"
    log_level: str = "INFO"
    port: int = 8000
    allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    rate_limit_per_minute: int = 10

    # Embeddings (must match offline ingestion)
    embedding_model_name: str = "BAAI/bge-small-en-v1.5"
    embedding_threads: int = 1
    fastembed_cache_path: str | None = None

    # Unified NumPy + SQLite index paths & retrieval settings
    index_db_path: str = str(BACKEND_ROOT / "data" / "index.sqlite")
    embeddings_npy_path: str = str(BACKEND_ROOT / "data" / "embeddings.npy")
    retrieval_top_k: int = 5
    rrf_k: int = 60

    # LLM Providers
    groq_api_key: str = ""
    google_api_key: str = ""
    groq_primary_model: str = "openai/gpt-oss-120b"
    groq_secondary_model: str = "openai/gpt-oss-20b"
    gemini_fallback_model: str = "gemini-3.1-flash-lite"
    llm_reasoning_effort: str = "low"
    llm_max_completion_tokens: int = 1024
    llm_temperature: float = 0.1

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
