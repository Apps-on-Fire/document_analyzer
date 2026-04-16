"""Data transfer object for chunk data."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ChunkDTO:
    """Lightweight representation of a chunk for API responses."""

    chunk_id: str
    parent_section_id: str
    text: str
    document_id: str
    citation_label: str
    page_start: int
    page_end: int
    has_embedding: bool = False
