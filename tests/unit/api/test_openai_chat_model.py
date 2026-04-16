"""Tests for the OpenAI Chat Model infrastructure adapter."""

from unittest.mock import MagicMock, patch

from src.infrastructure.llm.openai_chat_model import OpenAIChatModel


class TestOpenAIChatModel:
    """Tests for OpenAIChatModel with mocked openai client."""

    @patch("src.infrastructure.llm.openai_chat_model.openai.OpenAI")
    def test_generate_calls_api_with_correct_params(self, mock_openai_class):
        """generate() calls the completions API with expected arguments."""
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client

        mock_choice = MagicMock()
        mock_choice.message.content = '{"answer": "42"}'
        mock_response = MagicMock()
        mock_response.choices = [mock_choice]
        mock_client.chat.completions.create.return_value = mock_response

        model = OpenAIChatModel(api_key="test-key", model="gpt-4o-mini")
        result = model.generate("system prompt", "user question")

        mock_client.chat.completions.create.assert_called_once_with(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "system prompt"},
                {"role": "user", "content": "user question"},
            ],
            temperature=0.1,
            response_format={"type": "json_object"},
        )
        assert result == '{"answer": "42"}'

    @patch("src.infrastructure.llm.openai_chat_model.openai.OpenAI")
    def test_generate_returns_empty_when_content_is_none(self, mock_openai_class):
        """When the API returns None content, generate returns empty string."""
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client

        mock_choice = MagicMock()
        mock_choice.message.content = None
        mock_response = MagicMock()
        mock_response.choices = [mock_choice]
        mock_client.chat.completions.create.return_value = mock_response

        model = OpenAIChatModel(api_key="test-key")
        result = model.generate("sys", "usr")

        assert result == ""

    @patch("src.infrastructure.llm.openai_chat_model.openai.OpenAI")
    def test_default_model_is_gpt4o_mini(self, mock_openai_class):
        """Default model identifier is gpt-4o-mini."""
        mock_openai_class.return_value = MagicMock()

        model = OpenAIChatModel(api_key="key")
        assert model._model == "gpt-4o-mini"

    @patch("src.infrastructure.llm.openai_chat_model.openai.OpenAI")
    def test_custom_model(self, mock_openai_class):
        """Custom model identifier is stored."""
        mock_openai_class.return_value = MagicMock()

        model = OpenAIChatModel(api_key="key", model="gpt-4o")
        assert model._model == "gpt-4o"
