"""Chunk legal sections into overlapping text windows for embedding.

Walks the LegalNode tree, creates parent LegalSection records for each
section-level node, then splits section text into child Chunk objects
of approximately 550 tokens with 80 tokens of overlap.
"""

from __future__ import annotations

import logging
import uuid

import tiktoken

from src.domain.models.chunk import Chunk
from src.domain.models.legal_node import LegalNode
from src.domain.models.legal_section import LegalSection
from src.infrastructure.parsing.heading_rules import HeadingLevel

logger = logging.getLogger(__name__)

PARSER_VERSION = "1.0.0"
TARGET_TOKENS = 550
OVERLAP_TOKENS = 80

_ENCODING = tiktoken.get_encoding("cl100k_base")


def _count_tokens(text: str) -> int:
    """Return the token count using cl100k_base encoding."""
    return len(_ENCODING.encode(text))


def _split_into_paragraphs(text: str) -> list[str]:
    """Split text on blank lines or paragraph markers, keeping markers."""
    paragraphs: list[str] = []
    current: list[str] = []

    for line in text.split("\n"):
        stripped = line.strip()
        if not stripped:
            if current:
                paragraphs.append("\n".join(current))
                current = []
            continue
        current.append(stripped)

    if current:
        paragraphs.append("\n".join(current))
    return paragraphs


def _build_chunks_from_paragraphs(
    paragraphs: list[str],
    section: LegalSection,
    document_id: str,
    source_filename: str,
    title_year: int,
    title_number: int,
    appendix: str,
    embedding_model: str,
) -> list[Chunk]:
    """Split paragraphs into overlapping chunks of ~TARGET_TOKENS."""
    chunks: list[Chunk] = []
    current_parts: list[str] = []
    current_token_count = 0

    for para in paragraphs:
        para_tokens = _count_tokens(para)

        if current_token_count + para_tokens > TARGET_TOKENS and current_parts:
            chunk_text = "\n\n".join(current_parts)
            chunks.append(
                _make_chunk(
                    chunk_text,
                    section,
                    document_id,
                    source_filename,
                    title_year,
                    title_number,
                    appendix,
                    embedding_model,
                )
            )
            # Overlap: keep trailing paragraphs up to OVERLAP_TOKENS
            current_parts, current_token_count = _compute_overlap(current_parts)

        current_parts.append(para)
        current_token_count += para_tokens

    if current_parts:
        chunk_text = "\n\n".join(current_parts)
        chunks.append(
            _make_chunk(
                chunk_text,
                section,
                document_id,
                source_filename,
                title_year,
                title_number,
                appendix,
                embedding_model,
            )
        )

    return chunks


def _compute_overlap(parts: list[str]) -> tuple[list[str], int]:
    """Keep trailing paragraphs from parts up to OVERLAP_TOKENS."""
    overlap_parts: list[str] = []
    overlap_count = 0
    for para in reversed(parts):
        tokens = _count_tokens(para)
        if overlap_count + tokens > OVERLAP_TOKENS:
            break
        overlap_parts.insert(0, para)
        overlap_count += tokens
    return overlap_parts, overlap_count


def _make_chunk(
    text: str,
    section: LegalSection,
    document_id: str,
    source_filename: str,
    title_year: int,
    title_number: int,
    appendix: str,
    embedding_model: str,
) -> Chunk:
    """Create a single Chunk instance."""
    citation = _build_citation(
        title_number,
        section.part_number,
        section.subpart_label,
        section.section_number,
        source_filename=source_filename,
        page_start=section.page_start,
        page_end=section.page_end,
    )
    return Chunk(
        chunk_id=str(uuid.uuid4()),
        parent_section_id=section.section_id,
        text=text,
        document_id=document_id,
        source_filename=source_filename,
        title_year=title_year,
        title_number=title_number,
        part=section.part_number,
        subpart=section.subpart_label,
        section=section.section_number,
        appendix=appendix,
        page_start=section.page_start,
        page_end=section.page_end,
        citation_label=citation,
        embedding_model=embedding_model,
        parser_version=PARSER_VERSION,
    )


def _build_citation(
    title_number: int,
    part_number: str,
    subpart_label: str,
    section_number: str,
    source_filename: str = "",
    page_start: int | None = None,
    page_end: int | None = None,
) -> str:
    """Build a citation label like '1 CFR § 2.3, p. 5, sample1.pdf'."""
    parts = [f"{title_number} CFR"]
    if section_number:
        parts.append(f"§ {section_number}")
    elif part_number:
        parts.append(f"Part {part_number}")
    if subpart_label:
        parts.append(f"Subpart {subpart_label}")

    label = " ".join(parts)

    if page_start and page_end and page_start != page_end:
        label += f", pp. {page_start}-{page_end}"
    elif page_start:
        label += f", p. {page_start}"

    if source_filename:
        label += f", {source_filename}"

    return label


_SKIP_BODY_LEVELS = frozenset(
    {
        HeadingLevel.AUTHORITY,
        HeadingLevel.SOURCE,
        HeadingLevel.RESERVED,
        HeadingLevel.BODY,
    }
)

_MIN_BODY_TEXT_LENGTH = 50


def _collect_sections(
    node: LegalNode,
    document_id: str,
    inherited_part: str,
    inherited_subpart: str,
) -> list[tuple[LegalSection, str]]:
    """Recursively collect chunkable nodes as LegalSection objects.

    Collects formal ``§`` sections and also any structural node (part,
    subpart, appendix, root, etc.) that carries meaningful body text.
    This ensures prefaces, introductions, and explanatory content that
    live outside formal sections are still indexed and searchable.

    Returns list of (LegalSection, appendix_label) tuples.
    """
    results: list[tuple[LegalSection, str]] = []
    part = node.part_number or inherited_part
    subpart = node.subpart_label or inherited_subpart
    appendix = node.appendix_label

    if node.heading_level == HeadingLevel.SECTION:
        section = LegalSection(
            section_id=str(uuid.uuid4()),
            section_number=node.section_number,
            title=node.title,
            full_text=node.full_text(),
            part_number=part,
            subpart_label=subpart,
            page_start=node.page_start,
            page_end=node.page_end,
            document_id=document_id,
        )
        results.append((section, appendix))
    elif _has_indexable_body_text(node):
        section = LegalSection(
            section_id=str(uuid.uuid4()),
            section_number="",
            title=node.title,
            full_text=node.text,
            part_number=part,
            subpart_label=subpart,
            page_start=node.page_start,
            page_end=node.page_end,
            document_id=document_id,
        )
        results.append((section, appendix))

    for child in node.children:
        results.extend(_collect_sections(child, document_id, part, subpart))
    return results


def _has_indexable_body_text(node: LegalNode) -> bool:
    """Check if a non-section node has enough body text to be worth indexing.

    Args:
        node: The node to check.

    Returns:
        True if the node has substantial body text and is not metadata.
    """
    if node.heading_level in _SKIP_BODY_LEVELS:
        return False
    return len(node.text.strip()) >= _MIN_BODY_TEXT_LENGTH


def chunk_sections(
    root: LegalNode,
    document_id: str,
    source_filename: str,
    title_year: int,
    title_number: int,
    embedding_model: str = "text-embedding-3-small",
) -> list[Chunk]:
    """Walk the tree and produce chunks for all section-level nodes.

    Args:
        root: Root LegalNode of the parsed document tree.
        document_id: Source document identifier.
        source_filename: Original PDF filename.
        title_year: CFR title year.
        title_number: CFR title number.
        embedding_model: Name of the embedding model for metadata.

    Returns:
        List of Chunk objects ready for embedding.
    """
    section_pairs = _collect_sections(root, document_id, "", "")
    all_chunks: list[Chunk] = []

    for section, appendix in section_pairs:
        paragraphs = _split_into_paragraphs(section.full_text)
        if not paragraphs:
            continue
        chunks = _build_chunks_from_paragraphs(
            paragraphs,
            section,
            document_id,
            source_filename,
            title_year,
            title_number,
            appendix,
            embedding_model,
        )
        all_chunks.extend(chunks)

    logger.info(
        "Created %d chunks from %d sections for document %s",
        len(all_chunks),
        len(section_pairs),
        document_id,
    )
    return all_chunks
