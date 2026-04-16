"""Port (abstract interface) for document registration and status tracking."""

from abc import ABC, abstractmethod

from src.domain.models.source_document import SourceDocument


class DocumentRegistry(ABC):
    """Abstract interface for managing document metadata in a relational store."""

    @abstractmethod
    def register(self, document: SourceDocument) -> None:
        """Register a new source document.

        Args:
            document: The document metadata to persist.
        """
        ...

    @abstractmethod
    def update_status(self, document_id: str, status: str) -> None:
        """Update the ingestion status of a document.

        Args:
            document_id: Identifier of the document.
            status: New status value (e.g. 'processing', 'completed', 'failed').
        """
        ...

    @abstractmethod
    def get(self, document_id: str) -> SourceDocument | None:
        """Retrieve a document by its identifier.

        Args:
            document_id: Identifier of the document.

        Returns:
            The SourceDocument if found, None otherwise.
        """
        ...
