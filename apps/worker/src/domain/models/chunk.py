"""Domain model for a text chunk ready for embedding and indexing."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Chunk:
    """A chunk of legal text with metadata, suitable for vector indexing."""

    chunk_id: str
    parent_section_id: str
    text: str
    document_id: str
    source_filename: str
    title_year: int
    title_number: int
    part: str
    subpart: str
    section: str
    appendix: str
    page_start: int
    page_end: int
    citation_label: str
    embedding_model: str
    parser_version: str
    embedding: list[float] | None = None
