"""OpenAI Chat Completions implementation of the LLM port."""

import logging

import openai

from src.domain.ports.llm import LLMPort

logger = logging.getLogger(__name__)


class OpenAIChatModel(LLMPort):
    """LLM adapter that delegates to the OpenAI Chat Completions API.

    Args:
        api_key: OpenAI API key for authentication.
        model: Model identifier to use (default ``gpt-4o-mini``).
    """

    def __init__(self, api_key: str, model: str = "gpt-4o-mini") -> None:
        self._client = openai.OpenAI(api_key=api_key)
        self._model = model

    def generate(self, system_prompt: str, user_message: str) -> str:
        """Generate a JSON response via OpenAI Chat Completions.

        Args:
            system_prompt: The system-level instructions and evidence.
            user_message: The user's legal question.

        Returns:
            The model's response content as a string.

        Raises:
            openai.OpenAIError: If the API call fails.
        """
        logger.info("Calling OpenAI model '%s'", self._model)

        response = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            temperature=0.1,
            response_format={"type": "json_object"},
        )

        content = response.choices[0].message.content
        logger.info(
            "Received response from OpenAI (%d characters)",
            len(content) if content else 0,
        )
        return content or ""
