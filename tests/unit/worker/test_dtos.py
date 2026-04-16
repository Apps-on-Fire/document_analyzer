"""Tests for DTO dataclasses."""

from __future__ import annotations

from src.application.dto.chunk_dto import ChunkDTO
from src.application.dto.parsed_document_dto import ParsedDocumentDTO
from src.domain.models.legal_section import LegalSection


class TestChunkDTO:
    """Tests for ChunkDTO."""

    def test_creation_with_defaults(self):
        """ChunkDTO can be created with required fields and defaults."""
        dto = ChunkDTO(
            chunk_id="c-1",
            parent_section_id="s-1",
            text="Some text.",
            document_id="doc-1",
            citation_label="1 CFR § 1.1",
            page_start=1,
            page_end=2,
        )
        assert dto.chunk_id == "c-1"
        assert dto.has_embedding is False

    def test_creation_with_embedding_flag(self):
        """ChunkDTO has_embedding can be set to True."""
        dto = ChunkDTO(
            chunk_id="c-1",
            parent_section_id="s-1",
            text="Text.",
            document_id="doc-1",
            citation_label="1 CFR § 1.1",
            page_start=1,
            page_end=1,
            has_embedding=True,
        )
        assert dto.has_embedding is True

    def test_equality(self):
        """Two DTOs with same values are equal (dataclass)."""
        args = dict(
            chunk_id="c-1",
            parent_section_id="s-1",
            text="Text.",
            document_id="doc-1",
            citation_label="label",
            page_start=1,
            page_end=1,
        )
        assert ChunkDTO(**args) == ChunkDTO(**args)


class TestParsedDocumentDTO:
    """Tests for ParsedDocumentDTO."""

    def test_creation_with_defaults(self):
        """ParsedDocumentDTO can be created with required fields."""
        dto = ParsedDocumentDTO(
            document_id="doc-1",
            source_filename="test.pdf",
            title_year=2024,
            title_number=1,
            total_pages=10,
        )
        assert dto.document_id == "doc-1"
        assert dto.sections == []

    def test_creation_with_sections(self):
        """ParsedDocumentDTO accepts a list of LegalSection objects."""
        section = LegalSection(
            section_id="s-1",
            section_number="1.1",
            title="§ 1.1 Definitions.",
            full_text="Some text.",
            part_number="1",
            subpart_label="",
            page_start=1,
            page_end=2,
            document_id="doc-1",
        )
        dto = ParsedDocumentDTO(
            document_id="doc-1",
            source_filename="test.pdf",
            title_year=2024,
            title_number=1,
            total_pages=10,
            sections=[section],
        )
        assert len(dto.sections) == 1
        assert dto.sections[0].section_number == "1.1"

    def test_all_fields(self):
        """All fields are accessible."""
        dto = ParsedDocumentDTO(
            document_id="d",
            source_filename="f",
            title_year=2025,
            title_number=42,
            total_pages=100,
        )
        assert dto.title_year == 2025
        assert dto.title_number == 42
        assert dto.total_pages == 100
