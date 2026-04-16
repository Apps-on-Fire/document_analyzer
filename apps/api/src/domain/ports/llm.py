"""Port defining the contract for LLM text generation."""

from abc import ABC, abstractmethod


class LLMPort(ABC):
    """Abstract interface for large language model generation."""

    @abstractmethod
    def generate(self, system_prompt: str, user_message: str) -> str:
        """Generate a text completion given a system prompt and user message.

        Args:
            system_prompt: Instructions and context for the model.
            user_message: The user's question or input.

        Returns:
            The model's response as a string.
        """
        ...
