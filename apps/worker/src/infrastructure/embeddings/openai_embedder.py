"""Embedder implementation using the OpenAI API directly."""

from __future__ import annotations

import logging

from openai import OpenAI

from src.domain.ports.embedder import Embedder

logger = logging.getLogger(__name__)

_DEFAULT_MODEL = "text-embedding-3-small"
_MAX_BATCH_SIZE = 2048


class OpenAIEmbedder(Embedder):
    """Generate embeddings via the OpenAI embeddings endpoint."""

    def __init__(
        self,
        api_key: str,
        embedding_model: str = _DEFAULT_MODEL,
    ) -> None:
        """Initialise with an API key and optional model override.

        Args:
            api_key: OpenAI API key.
            embedding_model: Model identifier for embedding requests.
        """
        self._client = OpenAI(api_key=api_key)
        self._embedding_model = embedding_model

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for a batch of texts.

        Automatically splits large batches into sub-batches that fit
        within the API's per-request limit.

        Args:
            texts: Strings to embed.

        Returns:
            List of float vectors, one per input text.
        """
        all_embeddings: list[list[float]] = []

        for start in range(0, len(texts), _MAX_BATCH_SIZE):
            batch = texts[start : start + _MAX_BATCH_SIZE]
            response = self._client.embeddings.create(
                input=batch,
                model=self._embedding_model,
            )
            batch_embeddings = [item.embedding for item in response.data]
            all_embeddings.extend(batch_embeddings)
            logger.debug(
                "Embedded batch of %d texts (%d/%d)",
                len(batch),
                start + len(batch),
                len(texts),
            )

        return all_embeddings

    def model_name(self) -> str:
        """Return the embedding model identifier."""
        return self._embedding_model
