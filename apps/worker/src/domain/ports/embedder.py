"""Port (abstract interface) for generating text embeddings."""

from abc import ABC, abstractmethod


class Embedder(ABC):
    """Abstract interface for text embedding generation."""

    @abstractmethod
    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Generate embedding vectors for a list of texts.

        Args:
            texts: List of text strings to embed.

        Returns:
            List of embedding vectors (one per input text).
        """
        ...

    @abstractmethod
    def model_name(self) -> str:
        """Return the name/identifier of the embedding model in use."""
        ...
