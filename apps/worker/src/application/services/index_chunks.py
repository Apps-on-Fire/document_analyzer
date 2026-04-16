"""Service for indexing chunks into the search backend."""

from __future__ import annotations

import logging

from src.domain.models.chunk import Chunk
from src.domain.ports.chunk_index import ChunkIndex

logger = logging.getLogger(__name__)

DEFAULT_INDEX_NAME = "legal_chunks"


def index_chunks(
    chunks: list[Chunk],
    chunk_index: ChunkIndex,
    index_name: str = DEFAULT_INDEX_NAME,
) -> int:
    """Index a list of chunks with embeddings into the search engine.

    Args:
        chunks: Chunks with populated embeddings.
        chunk_index: A ChunkIndex port implementation.
        index_name: Target index name.

    Returns:
        Number of chunks successfully indexed.
    """
    if not chunks:
        logger.warning("No chunks to index")
        return 0

    indexed = chunk_index.index_chunks(chunks, index_name)
    logger.info("Indexed %d / %d chunks into %s", indexed, len(chunks), index_name)
    return indexed
