"""Domain model for a parsed legal section."""

from dataclasses import dataclass


@dataclass
class LegalSection:
    """A discrete legal section extracted from the document tree."""

    section_id: str
    section_number: str
    title: str
    full_text: str
    part_number: str
    subpart_label: str
    page_start: int
    page_end: int
    document_id: str
