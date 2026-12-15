"""Phase 2 verification tests for chunks and ONNX embedding parity."""

import json
from pathlib import Path

import numpy as np
from app.services.embeddings import embed_query

PROCESSED_DIR = Path(__file__).resolve().parent.parent / "data" / "processed"


def test_chunks_schema_and_table_headers():
    chunks = json.loads((PROCESSED_DIR / "chunks.json").read_text(encoding="utf-8"))
    assert len(chunks) > 500
    required = {
        "chunk_id",
        "doc_id",
        "doc_title",
        "source_file",
        "page",
        "section",
        "content_type",
        "text",
    }
    for idx, c in enumerate(chunks):
        assert set(c.keys()) == required
        assert c["chunk_id"] == idx
        assert len(c["text"].strip()) > 30
        if c["content_type"] == "table":
            assert "| --- |" in c["text"], f"Table chunk {idx} missing Markdown header separator"


def test_embeddings_shape_normalization_and_parity():
    chunks = json.loads((PROCESSED_DIR / "chunks.json").read_text(encoding="utf-8"))
    matrix = np.load(PROCESSED_DIR / "embeddings.npy")

    assert matrix.shape == (len(chunks), 384)
    assert matrix.dtype == np.float32
    assert np.isfinite(matrix).all()

    norms = np.linalg.norm(matrix, axis=1)
    assert np.allclose(norms, 1.0, atol=1e-5)

    # Parity check between offline ingestion embedding and online backend embed_query
    sample_idx = 10
    online_vec = embed_query(chunks[sample_idx]["text"])
    cosine_sim = float(np.dot(matrix[sample_idx], online_vec))
    assert cosine_sim >= 0.9999
