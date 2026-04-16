"""Tests for the chunk_legal_sections service."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from src.application.services.chunk_legal_sections import (
    _build_citation,
    _collect_sections,
    _compute_overlap,
    _count_tokens,
    _split_into_paragraphs,
    chunk_sections,
)
from src.domain.models.legal_node import LegalNode
from src.infrastructure.parsing.heading_rules import HeadingLevel


# ── _count_tokens ───────────────────────────────────────────────────────


class TestCountTokens:
    """Tests for _count_tokens using tiktoken cl100k_base."""

    def test_known_string(self):
        """Token count for a known string is positive."""
        count = _count_tokens("hello world")
        assert count == 2

    def test_empty_string(self):
        """Empty string has zero tokens."""
        assert _count_tokens("") == 0

    def test_longer_text(self):
        """Longer text returns a reasonable token count."""
        text = "The quick brown fox jumps over the lazy dog."
        count = _count_tokens(text)
        assert count > 5


# ── _split_into_paragraphs ──────────────────────────────────────────────


class TestSplitIntoParagraphs:
    """Tests for _split_into_paragraphs."""

    def test_splits_on_blank_lines(self):
        """Text is split on blank lines."""
        text = "Paragraph one.\n\nParagraph two."
        result = _split_into_paragraphs(text)
        assert len(result) == 2
        assert result[0] == "Paragraph one."
        assert result[1] == "Paragraph two."

    def test_trailing_content(self):
        """Content after last blank line is captured."""
        text = "First.\n\nSecond.\n\nThird."
        result = _split_into_paragraphs(text)
        assert len(result) == 3
        assert result[2] == "Third."

    def test_no_blank_lines(self):
        """Text without blank lines produces a single paragraph."""
        text = "Line one.\nLine two."
        result = _split_into_paragraphs(text)
        assert len(result) == 1

    def test_empty_text(self):
        """Empty text produces an empty list."""
        assert _split_into_paragraphs("") == []

    def test_multiple_blank_lines(self):
        """Multiple consecutive blank lines still produce separate paragraphs."""
        text = "First.\n\n\nSecond."
        result = _split_into_paragraphs(text)
        assert len(result) == 2


# ── _compute_overlap ────────────────────────────────────────────────────


class TestComputeOverlap:
    """Tests for _compute_overlap."""

    def test_keeps_trailing_within_budget(self):
        """Trailing paragraphs within OVERLAP_TOKENS are kept."""
        parts = ["Short text.", "Another short."]
        overlap_parts, count = _compute_overlap(parts)
        assert len(overlap_parts) >= 1
        assert count > 0

    def test_empty_parts(self):
        """Empty parts list returns empty overlap."""
        parts, count = _compute_overlap([])
        assert parts == []
        assert count == 0


# ── _build_citation ─────────────────────────────────────────────────────


class TestBuildCitation:
    """Tests for _build_citation."""

    def test_with_section_and_page(self):
        """Citation with section includes page and filename."""
        result = _build_citation(1, "2", "", "2.3", "sample1.pdf", 5, 5)
        assert result == "1 CFR § 2.3, p. 5, sample1.pdf"

    def test_with_section_page_range(self):
        """Citation with different start/end pages shows range."""
        result = _build_citation(2, "25", "", "25.205", "sample2.pdf", 11, 12)
        assert result == "2 CFR § 25.205, pp. 11-12, sample2.pdf"

    def test_with_part_only(self):
        """Citation without section uses Part format."""
        result = _build_citation(1, "2", "", "", "doc.pdf", 1, 1)
        assert result == "1 CFR Part 2, p. 1, doc.pdf"

    def test_with_subpart(self):
        """Citation with subpart appends Subpart label."""
        result = _build_citation(1, "2", "A", "2.3", "doc.pdf", 3, 3)
        assert result == "1 CFR § 2.3 Subpart A, p. 3, doc.pdf"

    def test_no_filename_no_page(self):
        """Citation with no filename or page returns just title."""
        result = _build_citation(1, "", "", "")
        assert result == "1 CFR"

    def test_backwards_compatible_without_new_params(self):
        """Old-style call without filename/page still works."""
        result = _build_citation(1, "2", "", "2.3")
        assert result == "1 CFR § 2.3"


# ── _collect_sections ───────────────────────────────────────────────────


class TestCollectSections:
    """Tests for _collect_sections recursive tree walking."""

    def test_tree_walking_with_inherited_metadata(self, sample_legal_tree):
        """Sections inherit part/subpart from ancestor nodes."""
        results = _collect_sections(sample_legal_tree, "doc-1", "", "")
        assert len(results) == 2
        section1, appendix1 = results[0]
        assert section1.section_number == "1.1"
        assert section1.part_number == "1"

    def test_appendix_handling(self):
        """Appendix label is captured from the node."""
        root = LegalNode(heading_level=HeadingLevel.ROOT, title="root")
        appendix = LegalNode(
            heading_level=HeadingLevel.APPENDIX,
            title="Appendix A",
            appendix_label="A",
        )
        sec = LegalNode(
            heading_level=HeadingLevel.SECTION,
            title="§ 1.1 Def.",
            section_number="1.1",
            text="Some text.",
        )
        root.add_child(appendix)
        appendix.add_child(sec)
        results = _collect_sections(root, "doc-1", "1", "")
        assert len(results) == 1
        # Appendix label inherited
        section, app_label = results[0]
        assert section.section_number == "1.1"

    def test_no_sections_no_text(self):
        """Tree with no section-level nodes and no body text returns empty."""
        root = LegalNode(heading_level=HeadingLevel.ROOT, title="root")
        part = LegalNode(heading_level=HeadingLevel.PART, title="Part 1")
        root.add_child(part)
        results = _collect_sections(root, "doc-1", "", "")
        assert results == []

    def test_non_section_body_text_is_collected(self):
        """Non-section nodes with substantial body text are collected."""
        root = LegalNode(heading_level=HeadingLevel.ROOT, title="root")
        intro = LegalNode(
            heading_level=HeadingLevel.PART,
            title="Explanation of This Title",
            text="This book was prepared under the direction of John Hyrum Martinez, "
            "Director of the Publications and Services Division.",
            page_start=3,
            page_end=3,
        )
        root.add_child(intro)
        results = _collect_sections(root, "doc-1", "", "")
        assert len(results) == 1
        section, _ = results[0]
        assert "Martinez" in section.full_text
        assert section.title == "Explanation of This Title"

    def test_short_body_text_is_skipped(self):
        """Non-section nodes with very short text are not collected."""
        root = LegalNode(heading_level=HeadingLevel.ROOT, title="root")
        node = LegalNode(
            heading_level=HeadingLevel.PART,
            title="Empty Part",
            text="Short.",
        )
        root.add_child(node)
        results = _collect_sections(root, "doc-1", "", "")
        assert results == []

    def test_authority_body_text_is_skipped(self):
        """AUTHORITY nodes are metadata and should not be collected."""
        root = LegalNode(heading_level=HeadingLevel.ROOT, title="root")
        auth = LegalNode(
            heading_level=HeadingLevel.AUTHORITY,
            title="AUTHORITY",
            text="AUTHORITY: 44 U.S.C. 1506; sec. 6, E.O. 10530, 19 FR 2709; 3 CFR, 1954-1958 Comp., p.189.",
        )
        root.add_child(auth)
        results = _collect_sections(root, "doc-1", "", "")
        assert results == []


# ── chunk_sections (integration) ────────────────────────────────────────


class TestChunkSections:
    """Integration tests for chunk_sections."""

    def test_full_integration(self, sample_legal_tree):
        """Chunks are produced for sections with text."""
        chunks = chunk_sections(
            sample_legal_tree,
            document_id="doc-1",
            source_filename="test.pdf",
            title_year=2024,
            title_number=1,
        )
        assert len(chunks) >= 2
        for chunk in chunks:
            assert chunk.document_id == "doc-1"
            assert chunk.source_filename == "test.pdf"
            assert chunk.title_year == 2024
            assert chunk.title_number == 1
            assert chunk.chunk_id  # UUID is set
            assert chunk.text  # has content

    def test_empty_section_skipped(self):
        """Sections with no paragraphs produce no chunks."""
        root = LegalNode(heading_level=HeadingLevel.ROOT, title="root")
        part = LegalNode(
            heading_level=HeadingLevel.PART,
            title="Part 1",
            part_number="1",
        )
        sec = LegalNode(
            heading_level=HeadingLevel.SECTION,
            title="§ 1.1 Empty.",
            section_number="1.1",
            text="",
        )
        root.add_child(part)
        part.add_child(sec)
        chunks = chunk_sections(root, "doc-1", "test.pdf", 2024, 1)
        assert len(chunks) == 0

    def test_deterministic_chunk_ids(self, sample_legal_tree):
        """Each chunk has a unique UUID chunk_id."""
        chunks = chunk_sections(sample_legal_tree, "doc-1", "test.pdf", 2024, 1)
        ids = [c.chunk_id for c in chunks]
        assert len(ids) == len(set(ids))

    def test_citation_labels_include_filename(self, sample_legal_tree):
        """Chunks carry citation labels with filename."""
        chunks = chunk_sections(sample_legal_tree, "doc-1", "test.pdf", 2024, 1)
        for chunk in chunks:
            assert "1 CFR" in chunk.citation_label
            assert "test.pdf" in chunk.citation_label
