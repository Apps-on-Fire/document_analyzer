"""FastAPI application entry point for the NextLex API service.

Configures CORS, registers routers, and sets up startup/shutdown hooks
for downstream connections.
"""

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes.health import router as health_router
from src.api.routes.query import router as query_router
from src.api.routes.documents import router as documents_router
from src.api.routes.upload import router as upload_router

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Manage application startup and shutdown lifecycle.

    On startup: load environment variables and ensure database tables exist.
    On shutdown: log a clean shutdown message.

    Args:
        app: The FastAPI application instance.

    Yields:
        Control back to the framework for the application lifetime.
    """
    load_dotenv()

    try:
        from nextlex_shared.config import get_settings
        from nextlex_shared.logging import configure_logging

        settings = get_settings()
        configure_logging(settings.LOG_LEVEL)
    except ImportError:
        logging.basicConfig(level=logging.INFO)

    logger.info("NextLex API starting up")

    try:
        from src.infrastructure.db.postgres import (
            ensure_documents_table,
            ensure_feedback_table,
        )
        from src.api.dependencies import _get_cached_settings

        cfg = _get_cached_settings()
        ensure_feedback_table(cfg["postgres_dsn"])
        ensure_documents_table(cfg["postgres_dsn"])
    except Exception as exc:
        logger.warning("Could not initialise database on startup: %s", exc)

    yield

    logger.info("NextLex API shutting down")


app = FastAPI(
    title="NextLex Legal QA API",
    version="0.1.0",
    description="Grounded legal question answering over CFR documents.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(query_router)
app.include_router(upload_router)
app.include_router(documents_router)
