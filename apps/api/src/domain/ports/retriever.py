"""Port defining the contract for evidence retrieval."""

from abc import ABC, abstractmethod

from src.domain.models.evidence import EvidenceChunk
from src.domain.models.query import LegalQuery


class Retriever(ABC):
    """Abstract retriever that fetches evidence chunks for a legal query."""

    @abstractmethod
    def retrieve(self, query: LegalQuery) -> list[EvidenceChunk]:
        """Retrieve ranked evidence chunks matching the query.

        Args:
            query: The legal query to search for.

        Returns:
            A list of evidence chunks sorted by relevance score descending.
        """
        ...
