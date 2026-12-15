"""Global FastAPI exception handlers that mask internal tracebacks."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded

from app.api.schemas import ErrorResponse
from app.logging_config import setup_logging

logger = setup_logging()


def register_exception_handlers(app: FastAPI) -> None:
    """Attach user-safe JSON error handlers to the FastAPI app."""

    @app.exception_handler(RateLimitExceeded)
    async def rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
        logger.warning("Rate limit exceeded | path=%s", request.url.path)
        body = ErrorResponse(
            error_code="RATE_LIMIT_EXCEEDED",
            message="Too many requests. Please wait a minute and try again.",
        )
        return JSONResponse(status_code=429, content=body.model_dump())

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        logger.info("Validation error | path=%s count=%d", request.url.path, len(exc.errors()))
        body = ErrorResponse(
            error_code="INVALID_REQUEST",
            message="Please enter a valid question (1 to 500 characters) and session ID.",
        )
        return JSONResponse(status_code=422, content=body.model_dump())

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error | path=%s type=%s", request.url.path, type(exc).__name__)
        body = ErrorResponse(
            error_code="INTERNAL_ERROR",
            message="Something went wrong while processing your request. Please try again shortly.",
        )
        return JSONResponse(status_code=500, content=body.model_dump())
