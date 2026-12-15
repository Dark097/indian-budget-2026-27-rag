"""Singleton FastEmbed ONNX embedding service with strict RAM/thread caps."""

from functools import lru_cache

import numpy as np
from fastembed import TextEmbedding

from app.config import get_settings


@lru_cache(maxsize=1)
def get_embedding_model() -> TextEmbedding:
    """Load the quantized ONNX embedding model once per process."""
    settings = get_settings()
    kwargs: dict = {
        "model_name": settings.embedding_model_name,
        "threads": settings.embedding_threads,
    }
    if settings.fastembed_cache_path:
        kwargs["cache_dir"] = settings.fastembed_cache_path
    return TextEmbedding(**kwargs)


def embed_query(text: str) -> np.ndarray:
    """Embed a single query string into an L2-normalized float32 vector."""
    model = get_embedding_model()
    vector = next(model.embed([text], batch_size=1))
    arr = np.asarray(vector, dtype=np.float32)
    norm = np.linalg.norm(arr)
    if norm > 0:
        arr = arr / norm
    return arr
