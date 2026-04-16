"""FastAPI dependency injection for infrastructure services.

Each dependency function lazily initialises its client on first call and
caches the instance for the lifetime of the process.
"""

import logging
from functools import lru_cache

from elasticsearch import Elasticsearch

from src.domain.ports.feedback_store import FeedbackStore
from src.domain.ports.llm import LLMPort
from src.domain.ports.prompt_store import PromptStore
from src.domain.ports.retriever import Retriever
from src.infrastructure.db.postgres import PostgresFeedbackStore
from src.infrastructure.llm.openai_chat_model import OpenAIChatModel
from src.infrastructure.prompts.file_prompt_store import FilePromptStore
from src.infrastructure.search.elasticsearch_retriever import (
    ElasticsearchRetriever,
)

logger = logging.getLogger(__name__)


def _load_settings() -> dict:
    """Load settings from the shared config module.

    Returns:
        A dictionary of configuration values.
    """
    try:
        from nextlex_shared.config import get_settings

        settings = get_settings()
        return {
            "openai_api_key": settings.OPENAI_API_KEY,
            "elasticsearch_url": settings.ELASTICSEARCH_URL,
            "postgres_dsn": settings.POSTGRES_DSN,
            "embedding_model": settings.EMBEDDING_MODEL,
            "chat_model": settings.CHAT_MODEL,
            "prompts_dir": settings.PROMPTS_DIR,
            "embedding_dimensions": settings.EMBEDDING_DIMENSIONS,
        }
    except ImportError:
        import os

        return {
            "openai_api_key": os.environ["OPENAI_API_KEY"],
            "elasticsearch_url": os.environ.get(
                "ELASTICSEARCH_URL", "http://localhost:9200"
            ),
            "postgres_dsn": os.environ.get(
                "POSTGRES_DSN",
                "postgresql://nextlex:nextlex@localhost:5432/nextlex",
            ),
            "embedding_model": os.environ.get(
                "EMBEDDING_MODEL", "text-embedding-3-small"
            ),
            "chat_model": os.environ.get("CHAT_MODEL", "gpt-4o-mini"),
            "prompts_dir": os.environ.get("PROMPTS_DIR", "prompts"),
            "embedding_dimensions": int(os.environ.get("EMBEDDING_DIMENSIONS", "1536")),
        }


@lru_cache(maxsize=1)
def _get_cached_settings() -> dict:
    """Return a cached settings dictionary."""
    return _load_settings()


def get_retriever() -> Retriever:
    """Provide the Elasticsearch-based retriever.

    Returns:
        A configured ElasticsearchRetriever instance.
    """
    cfg = _get_cached_settings()
    es_client = Elasticsearch(cfg["elasticsearch_url"])
    return ElasticsearchRetriever(
        es_client=es_client,
        openai_api_key=cfg["openai_api_key"],
        embedding_model=cfg["embedding_model"],
        embedding_dimensions=cfg["embedding_dimensions"],
    )


def get_llm() -> LLMPort:
    """Provide the OpenAI-based LLM.

    Returns:
        A configured OpenAIChatModel instance.
    """
    cfg = _get_cached_settings()
    return OpenAIChatModel(
        api_key=cfg["openai_api_key"],
        model=cfg["chat_model"],
    )


def get_prompt_store() -> PromptStore:
    """Provide the file-based prompt store.

    Resolves the prompts directory relative to the project root so
    the API can be started from any working directory.

    Returns:
        A configured FilePromptStore instance.
    """
    import os
    from pathlib import Path

    cfg = _get_cached_settings()
    prompts_dir = cfg["prompts_dir"]

    # If prompts_dir is relative and doesn't exist, try resolving from known roots
    if not Path(prompts_dir).is_absolute() and not Path(prompts_dir).exists():
        for parent in Path(__file__).resolve().parents:
            candidate = parent / prompts_dir
            if candidate.exists():
                prompts_dir = str(candidate)
                break

    return FilePromptStore(prompts_dir=prompts_dir)


def get_feedback_store() -> FeedbackStore:
    """Provide the PostgreSQL-based feedback store.

    Returns:
        A configured PostgresFeedbackStore instance.
    """
    cfg = _get_cached_settings()
    return PostgresFeedbackStore(dsn=cfg["postgres_dsn"])
