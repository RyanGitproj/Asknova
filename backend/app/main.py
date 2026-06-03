"""AskNova FastAPI application factory and startup/shutdown lifecycle."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.exceptions.handlers import register_exception_handlers
from app.middleware.logging import LoggingMiddleware
from app.middleware.rate_limit import RateLimitMiddleware
from app.routers import conversations, datasets, health, llm, query

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application startup and shutdown events.

    On startup:
        - Create the upload directory if it does not exist.
        - Create the FAISS index directory if it does not exist.

    On shutdown:
        - Log that the application is shutting down.
    """
    # ---- Startup ----
    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    logger.info("Upload directory ready: %s", upload_dir.resolve())

    faiss_dir = Path(settings.FAISS_INDEX_PATH)
    faiss_dir.mkdir(parents=True, exist_ok=True)
    logger.info("FAISS index directory ready: %s", faiss_dir.resolve())

    logger.info("AskNova application started")

    yield

    # ---- Shutdown ----
    logger.info("AskNova application shutting down")


def create_app() -> FastAPI:
    """Build and return the fully configured FastAPI application instance."""
    application = FastAPI(
        title="AskNova",
        version="1.0.0",
        description="AI-powered data analysis tool",
        lifespan=lifespan,
    )

    # ---- CORS (allow all origins for development) ----
    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ---- Custom middleware ----
    application.add_middleware(LoggingMiddleware)
    application.add_middleware(RateLimitMiddleware)

    # ---- Exception handlers ----
    register_exception_handlers(application)

    # ---- Routers ----
    application.include_router(health.router)
    application.include_router(datasets.router)
    application.include_router(conversations.router)
    application.include_router(query.router)
    application.include_router(llm.router)

    return application


app = create_app()
