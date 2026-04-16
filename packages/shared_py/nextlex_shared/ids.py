"""Canonical ID builders for documents, sections, and chunks.

Every entity in the system is identified by a deterministic, human-readable
string built from its position in the CFR hierarchy.
"""


def build_document_id(title_year: int, title_number: int, part: str) -> str:
    """Build a document-level ID.

    Args:
        title_year: Publication year of the CFR title (e.g. 2025).
        title_number: CFR title number (e.g. 1).
        part: Part identifier within the title (e.g. "1").

    Returns:
        A canonical document ID, e.g. ``"cfr/2025/title-1/part-1"``.
    """
    return f"cfr/{title_year}/title-{title_number}/part-{part}"


def build_section_id(
    document_id: str,
    subpart: str | None,
    section: str,
) -> str:
    """Build a section-level ID beneath a document.

    Args:
        document_id: The parent document ID.
        subpart: Optional subpart label (currently unused in the path but
            reserved for future hierarchy needs).
        section: Section number (e.g. "1.1").

    Returns:
        A canonical section ID, e.g.
        ``"cfr/2025/title-1/part-1/section-1.1"``.
    """
    return f"{document_id}/section-{section}"


def build_chunk_id(section_id: str, chunk_index: int) -> str:
    """Build a chunk-level ID within a section.

    Args:
        section_id: The parent section ID.
        chunk_index: Zero-based index of the chunk inside the section.

    Returns:
        A canonical chunk ID, e.g.
        ``"cfr/2025/title-1/part-1/section-1.1#chunk-0001"``.
    """
    return f"{section_id}#chunk-{chunk_index:04d}"


def build_citation_label(
    title_number: int,
    section: str,
    paragraph: str | None,
    page: int,
    source_filename: str,
) -> str:
    """Build a human-readable citation label.

    Args:
        title_number: CFR title number.
        section: Section number (e.g. "1.1").
        paragraph: Optional paragraph marker (e.g. "(a)").
        page: Page number in the source PDF.
        source_filename: Name of the source file.

    Returns:
        A citation string, e.g. ``"1 CFR \u00a7 1.1(a), page 5, sample1.pdf"``.
    """
    para = paragraph if paragraph else ""
    return f"{title_number} CFR \u00a7 {section}{para}, page {page}, {source_filename}"
