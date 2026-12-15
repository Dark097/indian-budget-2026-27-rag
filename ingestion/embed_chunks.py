"""Generate L2-normalized quantized ONNX embeddings for all chunks."""

import json
import sys
import time
from pathlib import Path

import numpy as np
from fastembed import TextEmbedding

PROCESSED_DIR = Path(__file__).resolve().parent.parent / "data" / "processed"
MODEL_NAME = "BAAI/bge-small-en-v1.5"


def embed_texts(texts: list[str], batch_size: int = 32) -> np.ndarray:
    """Embed texts using FastEmbed ONNX and L2-normalize every row."""
    model = TextEmbedding(model_name=MODEL_NAME, threads=1)
    vectors = list(model.embed(texts, batch_size=batch_size))
    matrix = np.asarray(vectors, dtype=np.float32)
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1.0, norms)
    return matrix / norms


def main() -> int:
    chunks_path = PROCESSED_DIR / "chunks.json"
    chunks = json.loads(chunks_path.read_text(encoding="utf-8"))
    texts = [c["text"] for c in chunks]

    print(f"[EMBED] Embedding {len(texts)} chunks with {MODEL_NAME} (threads=1) ...")
    t0 = time.perf_counter()
    matrix = embed_texts(texts)
    elapsed = round(time.perf_counter() - t0, 2)

    out_path = PROCESSED_DIR / "embeddings.npy"
    np.save(out_path, matrix)
    size_mb = round(out_path.stat().st_size / (1024 * 1024), 2)
    print(f"[DONE] Shape: {matrix.shape} | Dtype: {matrix.dtype} | Size: {size_mb} MB | Time: {elapsed}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
