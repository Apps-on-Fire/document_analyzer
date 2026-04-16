"""Port defining the contract for citation formatting."""

from abc import ABC, abstractmethod

from src.domain.models.evidence import EvidenceChunk


class CitationFormatter(ABC):
    """Abstract formatter that converts evidence chunks into citation dicts."""

    @abstractmethod
    def format_citations(self, evidence: list[EvidenceChunk]) -> list[dict]:
        """Format a list of evidence chunks into structured citation records.

        Args:
            evidence: The evidence chunks to format.

        Returns:
            A list of citation dictionaries with chunk_id and citation_label.
        """
        ...
