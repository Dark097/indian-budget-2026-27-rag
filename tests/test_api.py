"""Phase 6 tests for FastAPI endpoints, validation, proxy rate limits, and error masking."""

from unittest.mock import patch

from app.main import create_app
from fastapi.testclient import TestClient


def test_health_and_documents_endpoints():
    app = create_app()
    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        h_data = health.json()
        assert h_data["status"] == "ok"
        assert h_data["chunk_count"] == 619
        assert h_data["rss_mb"] < 380.0

        docs = client.get("/api/documents")
        assert docs.status_code == 200
        doc_ids = {d["doc_id"] for d in docs.json()}
        assert doc_ids == {"budget_speech", "tax_memo", "budget_at_a_glance", "fiscal_policy"}


def test_chat_validation_and_session_clear():
    app = create_app()
    with TestClient(app) as client:
        # > 500 chars must return clean 422
        too_long = client.post(
            "/api/chat",
            json={"session_id": "s1", "message": "x" * 501},
        )
        assert too_long.status_code == 422
        assert too_long.json()["error_code"] == "INVALID_REQUEST"

        fake_result = {
            "answer": "Fiscal deficit is 4.3% of GDP.",
            "citations": [
                {
                    "doc_id": "budget_at_a_glance",
                    "doc_title": "Budget at a Glance 2026-27",
                    "source_file": "bag1.pdf",
                    "page": 3,
                    "section": "BUDGET AT A GLANCE",
                    "content_type": "text",
                    "snippet": "Fiscal Deficit 4.3%",
                }
            ],
            "provider": "groq",
            "model": "openai/gpt-oss-120b",
            "total_tokens": 120,
            "fallback_used": False,
            "status": "ok",
            "cached": False,
        }
        with patch("app.api.routes.run_rag_query", return_value=fake_result):
            ok_resp = client.post(
                "/api/chat",
                json={"session_id": "user-123", "message": "Fiscal deficit target?"},
                headers={"X-Forwarded-For": "203.0.113.10"},
            )
        assert ok_resp.status_code == 200
        data = ok_resp.json()
        assert data["session_id"] == "user-123"
        assert data["citations"][0]["page"] == 3

        cleared = client.delete("/api/session/user-123")
        assert cleared.status_code == 200


def test_unhandled_error_masks_internal_traceback():
    app = create_app()
    with (
        TestClient(app, raise_server_exceptions=False) as client,
        patch("app.api.routes.run_rag_query", side_effect=RuntimeError("SECRET_DB_CRASH")),
    ):
        resp = client.post(
            "/api/chat",
            json={"session_id": "err-session", "message": "test error"},
            headers={"X-Forwarded-For": "203.0.113.99"},
        )
    assert resp.status_code == 500
    body = resp.json()
    assert body["error_code"] == "INTERNAL_ERROR"
    assert "SECRET_DB_CRASH" not in resp.text
