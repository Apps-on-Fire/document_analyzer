"""Port (abstract interface) for indexing chunks into a search engine."""

from abc import ABC, abstractmethod

from src.domain.models.chunk import Chunk


class ChunkIndex(ABC):
    """Abstract interface for bulk-indexing chunks into a search backend."""

    @abstractmethod
    def index_chunks(self, chunks: list[Chunk], index_name: str) -> int:
        """Index a batch of chunks into the search engine.

        Args:
            chunks: List of Chunk objects with embeddings populated.
            index_name: Target index/collection name.

        Returns:
            Number of chunks successfully indexed.
        """
        ...

    @abstractmethod
    def delete_by_document(self, document_id: str, index_name: str) -> int:
        """Delete all chunks belonging to a specific document.

        Args:
            document_id: The document whose chunks should be removed.
            index_name: Target index/collection name.

        Returns:
            Number of chunks deleted.
        """
        ...
