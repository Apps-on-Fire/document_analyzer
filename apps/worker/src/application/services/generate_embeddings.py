"""Service for generating embeddings on a list of chunks."""

from __future__ import annotations

import logging

from src.domain.models.chunk import Chunk
from src.domain.ports.embedder import Embedder

logger = logging.getLogger(__name__)

_BATCH_SIZE = 512


def generate_embeddings(chunks: list[Chunk], embedder: Embedder) -> list[Chunk]:
    """Populate the embedding field on each chunk.

    Sends chunk texts to the embedder in batches and writes the
    resulting vectors back onto the Chunk objects in place.

    Args:
        chunks: Chunks whose ``embedding`` field should be filled.
        embedder: An Embedder port implementation.

    Returns:
        The same list of chunks, now with embeddings populated.
    """
    texts = [c.text for c in chunks]

    all_vectors: list[list[float]] = []
    for start in range(0, len(texts), _BATCH_SIZE):
        batch = texts[start : start + _BATCH_SIZE]
        vectors = embedder.embed_texts(batch)
        all_vectors.extend(vectors)

    for chunk, vector in zip(chunks, all_vectors, strict=True):
        chunk.embedding = vector

    logger.info(
        "Generated embeddings for %d chunks using %s",
        len(chunks),
        embedder.model_name(),
    )
    return chunks
