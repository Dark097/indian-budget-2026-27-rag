"""FastAPI application entrypoint with startup warmup, CORS, and rate limiting."""

import time
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.errors import register_exception_handlers
from app.api.routes import limiter
from app.api.routes import router as api_router
from app.config import get_settings
from app.logging_config import setup_logging
from app.rag.graph import get_rag_graph
from app.services.embeddings import get_embedding_model
from app.services.vectorstore import get_vector_store


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Warm up ONNX embeddings, unified index, and compiled LangGraph at startup."""
    settings = get_settings()
    logger = setup_logging(settings.log_level)
    start = time.perf_counter()
    get_embedding_model()
    get_vector_store()
    get_rag_graph()
    app.state.startup_seconds = round(time.perf_counter() - start, 3)
    logger.info("Startup warmup complete in %.3fs", app.state.startup_seconds)
    yield


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()
    app = FastAPI(
        title="Indian Budget 2026-27 RAG API",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.limiter = limiter

    origins = [o.strip() for o in settings.allowed_origins.split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type"],
    )

    register_exception_handlers(app)
    app.include_router(api_router)
    return app


app = create_app()
