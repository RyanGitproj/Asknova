"""Global exception handlers registered in the FastAPI application."""

import logging
from fastapi import Request
from fastapi.responses import JSONResponse

from app.exceptions import (
    FileProcessingError,
    LLMError,
    NotFoundError,
    RateLimitError,
    ValidationError,
)

logger = logging.getLogger(__name__)


async def not_found_handler(request: Request, exc: NotFoundError) -> JSONResponse:
    """Handle NotFoundError — 404."""
    logger.warning("NotFoundError: %s path=%s", exc.detail, request.url.path)
    return JSONResponse(
        status_code=404,
        content={"detail": exc.detail},
    )


async def validation_error_handler(request: Request, exc: ValidationError) -> JSONResponse:
    """Handle ValidationError — 422."""
    logger.warning("ValidationError: %s path=%s", exc.detail, request.url.path)
    return JSONResponse(
        status_code=422,
        content={"detail": exc.detail},
    )


async def file_processing_handler(request: Request, exc: FileProcessingError) -> JSONResponse:
    """Handle FileProcessingError — 422."""
    logger.error("FileProcessingError: %s path=%s", exc.detail, request.url.path)
    return JSONResponse(
        status_code=422,
        content={"detail": exc.detail},
    )


async def llm_error_handler(request: Request, exc: LLMError) -> JSONResponse:
    """Handle LLMError — 502."""
    logger.error("LLMError: %s path=%s", exc.detail, request.url.path)
    return JSONResponse(
        status_code=502,
        content={"detail": exc.detail},
    )


async def rate_limit_handler(request: Request, exc: RateLimitError) -> JSONResponse:
    """Handle RateLimitError — 429."""
    logger.warning("RateLimitError: %s path=%s", exc.detail, request.url.path)
    return JSONResponse(
        status_code=429,
        content={"detail": exc.detail},
    )


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch-all handler for unhandled exceptions — 500."""
    logger.exception(
        "Unhandled exception: %s path=%s", str(exc), request.url.path
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )


def register_exception_handlers(app) -> None:
    """Attach all custom exception handlers to a FastAPI application instance."""
    app.add_exception_handler(NotFoundError, not_found_handler)
    app.add_exception_handler(ValidationError, validation_error_handler)
    app.add_exception_handler(FileProcessingError, file_processing_handler)
    app.add_exception_handler(LLMError, llm_error_handler)
    app.add_exception_handler(RateLimitError, rate_limit_handler)
    app.add_exception_handler(Exception, generic_exception_handler)
