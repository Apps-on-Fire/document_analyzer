"""Tests for nextlex_shared.config — application settings."""

import pytest

from nextlex_shared.config import Settings, get_settings


@pytest.fixture(autouse=True)
def _clear_settings_cache():
    """Clear the lru_cache on get_settings before every test."""
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


class TestSettings:
    """Tests for the Settings model."""

    def test_defaults_with_required_key(self, monkeypatch):
        """When OPENAI_API_KEY is set, all other fields use defaults."""
        monkeypatch.setenv("OPENAI_API_KEY", "sk-test-key")
        s = Settings()
        assert s.OPENAI_API_KEY == "sk-test-key"
        assert s.ELASTICSEARCH_URL == "http://localhost:9200"
        assert s.POSTGRES_DSN == "postgresql://nextlex:nextlex@localhost:5434/nextlex"
        assert s.REDIS_URL == "redis://localhost:6379/0"
        assert s.MINIO_ENDPOINT == "localhost:9000"
        assert s.MINIO_ACCESS_KEY == "minioadmin"
        assert s.MINIO_SECRET_KEY == "minioadmin"
        assert s.MINIO_BUCKET == "legal-documents"
        assert s.EMBEDDING_MODEL == "text-embedding-3-small"
        assert s.CHAT_MODEL == "gpt-4o-mini"
        assert s.PROMPTS_DIR == "prompts"
        assert s.LOG_LEVEL == "INFO"
        assert s.EMBEDDING_DIMENSIONS == 1536

    def test_missing_openai_key_raises(self, monkeypatch, tmp_path):
        """Omitting the required OPENAI_API_KEY raises a validation error."""
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        # Override the env_file to avoid reading from the project's .env
        monkeypatch.chdir(tmp_path)
        with pytest.raises(Exception):
            Settings(_env_file=str(tmp_path / ".env.nonexistent"))

    def test_custom_overrides(self, monkeypatch):
        """Environment variables override default values."""
        monkeypatch.setenv("OPENAI_API_KEY", "sk-custom")
        monkeypatch.setenv("ELASTICSEARCH_URL", "http://es:9200")
        monkeypatch.setenv("LOG_LEVEL", "DEBUG")
        monkeypatch.setenv("EMBEDDING_DIMENSIONS", "768")

        s = Settings()
        assert s.ELASTICSEARCH_URL == "http://es:9200"
        assert s.LOG_LEVEL == "DEBUG"
        assert s.EMBEDDING_DIMENSIONS == 768


class TestGetSettings:
    """Tests for the get_settings singleton."""

    def test_returns_settings_instance(self, monkeypatch):
        """get_settings returns a Settings instance."""
        monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
        s = get_settings()
        assert isinstance(s, Settings)

    def test_cached_singleton(self, monkeypatch):
        """Repeated calls return the same object (lru_cache)."""
        monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
        first = get_settings()
        second = get_settings()
        assert first is second
