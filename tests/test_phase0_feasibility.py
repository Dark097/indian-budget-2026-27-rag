"""Phase 0 feasibility tests for embeddings, FastAPI startup, and RAM."""

import numpy as np
from app.main import app
from app.services.embeddings import embed_query
from fastapi.testclient import TestClient


def test_embed_query_is_normalized_384d():
    """Verify FastEmbed returns a 384-dim L2-normalized float32 vector."""
    vec = embed_query("Income tax slab rates for FY 2026-27")
    assert vec.dtype == np.float32
    assert vec.shape == (384,)
    assert np.isclose(np.linalg.norm(vec), 1.0, atol=1e-5)


def test_health_endpoint_stays_under_ram_target():
    """Verify FastAPI lifespan warmup and RSS memory remain under 380 MB."""
    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        h_data = health.json()
        assert h_data["status"] == "ok"
        assert h_data["chunk_count"] == 619
        assert h_data["rss_mb"] < 380.0
