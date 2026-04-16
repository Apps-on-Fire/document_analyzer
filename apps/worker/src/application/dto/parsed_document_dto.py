"""Data transfer object for a parsed legal document."""

from __future__ import annotations

from dataclasses import dataclass, field

from src.domain.models.legal_section import LegalSection


@dataclass
class ParsedDocumentDTO:
    """Carries the result of parsing a legal PDF."""

    document_id: str
    source_filename: str
    title_year: int
    title_number: int
    total_pages: int
    sections: list[LegalSection] = field(default_factory=list)
