"""Application configuration loaded from environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Central configuration for all NextLex services.

    Values are read from environment variables (case-insensitive).
    A ``.env`` file in the working directory is loaded automatically.
    """

    OPENAI_API_KEY: str
    ELASTICSEARCH_URL: str = "http://localhost:9200"
    POSTGRES_DSN: str = "postgresql://nextlex:nextlex@localhost:5434/nextlex"
    REDIS_URL: str = "redis://localhost:6379/0"
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "legal-documents"
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    CHAT_MODEL: str = "gpt-4o-mini"
    PROMPTS_DIR: str = "prompts"
    LOG_LEVEL: str = "INFO"
    EMBEDDING_DIMENSIONS: int = 1536

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached singleton of the application settings."""
    return Settings()
