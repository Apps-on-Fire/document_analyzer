"""Domain model for a single piece of retrieved evidence."""

from dataclasses import dataclass


@dataclass
class EvidenceChunk:
    """A scored text chunk returned by the retrieval pipeline.

    Attributes:
        chunk_id: Canonical identifier for this chunk.
        citation_label: Human-readable citation string.
        text: The raw text content of the chunk.
        parent_section_id: ID of the parent section this chunk belongs to.
        score: Relevance score assigned during retrieval.
        metadata: Arbitrary metadata dictionary (title, part, page, etc.).
    """

    chunk_id: str
    citation_label: str
    text: str
    parent_section_id: str
    score: float
    metadata: dict
