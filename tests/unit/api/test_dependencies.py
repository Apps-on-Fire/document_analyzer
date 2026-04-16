"""Tests for the FastAPI dependency injection module."""

from unittest.mock import patch

from src.api.dependencies import (
    get_feedback_store,
    get_llm,
    get_prompt_store,
    get_retriever,
    _load_settings,
)


_FAKE_SETTINGS = {
    "openai_api_key": "sk-test-key",
    "elasticsearch_url": "http://localhost:9200",
    "postgres_dsn": "postgresql://test:test@localhost/test",
    "embedding_model": "text-embedding-3-small",
    "chat_model": "gpt-4o-mini",
    "prompts_dir": "/tmp/prompts",
    "embedding_dimensions": 1536,
}


class TestLoadSettings:
    """Tests for _load_settings with and without nextlex_shared."""

    @patch.dict(
        "os.environ",
        {
            "OPENAI_API_KEY": "sk-env-key",
            "ELASTICSEARCH_URL": "http://es:9200",
            "POSTGRES_DSN": "postgresql://pg",
            "EMBEDDING_MODEL": "text-embedding-3-small",
            "CHAT_MODEL": "gpt-4o-mini",
            "PROMPTS_DIR": "/prompts",
            "EMBEDDING_DIMENSIONS": "256",
        },
    )
    def test_fallback_to_env_vars(self):
        """When nextlex_shared is unavailable, settings come from env vars."""
        # Force ImportError on the shared config import
        with patch.dict(
            "sys.modules", {"nextlex_shared": None, "nextlex_shared.config": None}
        ):
            loaded = _load_settings()

        assert loaded["openai_api_key"] == "sk-env-key"
        assert loaded["embedding_dimensions"] == 256


class TestGetRetriever:
    """Tests for get_retriever dependency."""

    @patch("src.api.dependencies._get_cached_settings", return_value=_FAKE_SETTINGS)
    @patch("src.api.dependencies.Elasticsearch")
    @patch("src.api.dependencies.ElasticsearchRetriever")
    def test_returns_elasticsearch_retriever(
        self, mock_retriever_cls, mock_es_cls, mock_settings
    ):
        """get_retriever creates an ElasticsearchRetriever with correct config."""
        mock_retriever_cls.return_value = "mock_retriever"

        retriever = get_retriever()

        mock_es_cls.assert_called_once_with("http://localhost:9200")
        mock_retriever_cls.assert_called_once()
        call_kwargs = mock_retriever_cls.call_args.kwargs
        assert call_kwargs["openai_api_key"] == "sk-test-key"
        assert call_kwargs["embedding_model"] == "text-embedding-3-small"
        assert call_kwargs["embedding_dimensions"] == 1536
        assert retriever == "mock_retriever"


class TestGetLLM:
    """Tests for get_llm dependency."""

    @patch("src.api.dependencies._get_cached_settings", return_value=_FAKE_SETTINGS)
    @patch("src.api.dependencies.OpenAIChatModel")
    def test_returns_openai_chat_model(self, mock_model_cls, mock_settings):
        """get_llm creates an OpenAIChatModel with correct config."""
        mock_model_cls.return_value = "mock_llm"

        llm_instance = get_llm()

        mock_model_cls.assert_called_once_with(
            api_key="sk-test-key",
            model="gpt-4o-mini",
        )
        assert llm_instance == "mock_llm"


class TestGetPromptStore:
    """Tests for get_prompt_store dependency."""

    @patch("src.api.dependencies._get_cached_settings", return_value=_FAKE_SETTINGS)
    @patch("src.api.dependencies.FilePromptStore")
    def test_returns_file_prompt_store(self, mock_store_cls, mock_settings):
        """get_prompt_store creates a FilePromptStore with correct dir."""
        mock_store_cls.return_value = "mock_store"

        store_instance = get_prompt_store()

        mock_store_cls.assert_called_once_with(prompts_dir="/tmp/prompts")
        assert store_instance == "mock_store"


class TestGetFeedbackStore:
    """Tests for get_feedback_store dependency."""

    @patch("src.api.dependencies._get_cached_settings", return_value=_FAKE_SETTINGS)
    @patch("src.api.dependencies.PostgresFeedbackStore")
    def test_returns_postgres_feedback_store(self, mock_store_cls, mock_settings):
        """get_feedback_store creates a PostgresFeedbackStore with correct dsn."""
        mock_store_cls.return_value = "mock_store"

        store_instance = get_feedback_store()

        mock_store_cls.assert_called_once_with(
            dsn="postgresql://test:test@localhost/test"
        )
        assert store_instance == "mock_store"
