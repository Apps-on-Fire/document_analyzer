"""Tests for nextlex_shared.ids — canonical ID builders."""

import pytest

from nextlex_shared.ids import (
    build_chunk_id,
    build_citation_label,
    build_document_id,
    build_section_id,
)


# ── build_document_id ────────────────────────────────────────────────────────


class TestBuildDocumentId:
    """Tests for build_document_id."""

    def test_basic(self):
        """Standard CFR document ID."""
        assert build_document_id(2025, 1, "1") == "cfr/2025/title-1/part-1"

    @pytest.mark.parametrize(
        "year, title, part, expected",
        [
            (2024, 42, "100", "cfr/2024/title-42/part-100"),
            (2023, 7, "2a", "cfr/2023/title-7/part-2a"),
            (2000, 99, "0", "cfr/2000/title-99/part-0"),
        ],
    )
    def test_various_inputs(self, year, title, part, expected):
        """Different years, titles, and parts produce correct IDs."""
        assert build_document_id(year, title, part) == expected


# ── build_section_id ─────────────────────────────────────────────────────────


class TestBuildSectionId:
    """Tests for build_section_id."""

    def test_without_subpart(self):
        """Subpart is None — currently unused in the path."""
        doc_id = "cfr/2025/title-1/part-1"
        result = build_section_id(doc_id, None, "1.1")
        assert result == "cfr/2025/title-1/part-1/section-1.1"

    def test_with_subpart(self):
        """Even when subpart is provided, the path ignores it."""
        doc_id = "cfr/2025/title-1/part-1"
        result = build_section_id(doc_id, "A", "2.3")
        assert result == "cfr/2025/title-1/part-1/section-2.3"

    def test_compound_section(self):
        """Section numbers with more complex identifiers."""
        doc_id = "cfr/2024/title-42/part-100"
        result = build_section_id(doc_id, None, "100.504")
        assert result == "cfr/2024/title-42/part-100/section-100.504"


# ── build_chunk_id ───────────────────────────────────────────────────────────


class TestBuildChunkId:
    """Tests for build_chunk_id."""

    def test_zero_index(self):
        """First chunk is zero-padded to 4 digits."""
        section_id = "cfr/2025/title-1/part-1/section-1.1"
        assert build_chunk_id(section_id, 0) == (
            "cfr/2025/title-1/part-1/section-1.1#chunk-0000"
        )

    def test_single_digit(self):
        """Single-digit index is zero-padded."""
        section_id = "cfr/2025/title-1/part-1/section-1.1"
        assert build_chunk_id(section_id, 1) == (
            "cfr/2025/title-1/part-1/section-1.1#chunk-0001"
        )

    def test_four_digit_index(self):
        """Large index still works with 4-digit padding."""
        section_id = "cfr/2025/title-1/part-1/section-1.1"
        assert build_chunk_id(section_id, 9999) == (
            "cfr/2025/title-1/part-1/section-1.1#chunk-9999"
        )

    def test_exceeds_four_digits(self):
        """Index above 9999 produces 5+ digits (no truncation)."""
        section_id = "cfr/2025/title-1/part-1/section-1.1"
        assert build_chunk_id(section_id, 10000) == (
            "cfr/2025/title-1/part-1/section-1.1#chunk-10000"
        )


# ── build_citation_label ─────────────────────────────────────────────────────


class TestBuildCitationLabel:
    """Tests for build_citation_label."""

    def test_with_paragraph(self):
        """Citation includes paragraph marker."""
        result = build_citation_label(1, "1.1", "(a)", 5, "sample1.pdf")
        assert result == "1 CFR \u00a7 1.1(a), page 5, sample1.pdf"

    def test_without_paragraph(self):
        """Paragraph is None — no paragraph marker in output."""
        result = build_citation_label(42, "100.3", None, 12, "rules.pdf")
        assert result == "42 CFR \u00a7 100.3, page 12, rules.pdf"

    def test_empty_string_paragraph(self):
        """Empty-string paragraph is treated like None (falsy)."""
        result = build_citation_label(7, "2.1", "", 1, "doc.pdf")
        assert result == "7 CFR \u00a7 2.1, page 1, doc.pdf"

    @pytest.mark.parametrize(
        "title_number, section, paragraph, page, filename, expected",
        [
            (
                29,
                "1604.10",
                "(b)(2)",
                99,
                "labor.pdf",
                "29 CFR \u00a7 1604.10(b)(2), page 99, labor.pdf",
            ),
            (
                50,
                "17.1",
                None,
                1,
                "wildlife.pdf",
                "50 CFR \u00a7 17.1, page 1, wildlife.pdf",
            ),
        ],
    )
    def test_parametrized(
        self,
        title_number,
        section,
        paragraph,
        page,
        filename,
        expected,
    ):
        """Various realistic citation labels."""
        result = build_citation_label(
            title_number,
            section,
            paragraph,
            page,
            filename,
        )
        assert result == expected
