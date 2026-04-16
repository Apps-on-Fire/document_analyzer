"""Tests for the normalize_legal_text service."""

from __future__ import annotations

from src.domain.ports.text_extractor import PageBlock
from src.application.services.normalize_legal_text import (
    merge_wrapped_lines,
    normalize_page_text,
    remove_running_headers,
    repair_hyphenation,
)


# ── remove_running_headers ──────────────────────────────────────────────


class TestRemoveRunningHeaders:
    """Tests for remove_running_headers."""

    def test_strips_cfr_header(self):
        """CFR edition headers are removed from page text."""
        pages = [
            PageBlock(
                page_number=1,
                text="1 CFR Ch. I (1-1-2024 Edition)\nActual content here.",
            ),
        ]
        result = remove_running_headers(pages)
        assert len(result) == 1
        assert "CFR Ch." not in result[0].text
        assert "Actual content here." in result[0].text

    def test_strips_page_numbers(self):
        """Standalone page numbers are removed."""
        pages = [
            PageBlock(page_number=1, text="Content line.\n42\nMore content."),
        ]
        result = remove_running_headers(pages)
        assert "42" not in result[0].text
        assert "Content line." in result[0].text
        assert "More content." in result[0].text

    def test_keeps_normal_lines(self):
        """Normal text lines are preserved."""
        pages = [
            PageBlock(page_number=1, text="This is legal text.\nAnother line."),
        ]
        result = remove_running_headers(pages)
        assert result[0].text == "This is legal text.\nAnother line."

    def test_preserves_page_number_metadata(self):
        """Page number field is carried over."""
        pages = [PageBlock(page_number=5, text="Some text.")]
        result = remove_running_headers(pages)
        assert result[0].page_number == 5


# ── merge_wrapped_lines ─────────────────────────────────────────────────


class TestMergeWrappedLines:
    """Tests for merge_wrapped_lines."""

    def test_merges_continuation(self):
        """Previous line without terminal punctuation merges with lowercase next."""
        text = "The regulation\napplies to all"
        result = merge_wrapped_lines(text)
        assert result == "The regulation applies to all"

    def test_preserves_paragraph_markers(self):
        """Paragraph markers like (a) are not merged with previous line."""
        text = "Some heading text\n(a) First item."
        result = merge_wrapped_lines(text)
        lines = result.split("\n")
        assert len(lines) == 2
        assert "(a) First item." in lines[1]

    def test_preserves_empty_lines(self):
        """Blank lines in input become empty strings in output."""
        text = "Paragraph one.\n\nParagraph two."
        result = merge_wrapped_lines(text)
        assert "\n\n" in result

    def test_no_merge_after_terminal_punctuation(self):
        """Lines ending with period/colon/semicolon do not merge."""
        text = "First sentence.\nsecond sentence."
        result = merge_wrapped_lines(text)
        lines = result.split("\n")
        assert len(lines) == 2

    def test_empty_input(self):
        """Empty string returns empty string."""
        assert merge_wrapped_lines("") == ""


# ── repair_hyphenation ──────────────────────────────────────────────────


class TestRepairHyphenation:
    """Tests for repair_hyphenation."""

    def test_fixes_broken_word(self):
        """Word split across lines by hyphen is rejoined."""
        text = "regu-\nlation"
        assert repair_hyphenation(text) == "regulation"

    def test_no_false_positive_inline(self):
        """Inline hyphens are not modified."""
        text = "well-known fact"
        assert repair_hyphenation(text) == "well-known fact"

    def test_multiple_hyphenations(self):
        """Multiple hyphenation breaks in one text are all repaired."""
        text = "regu-\nlation and admin-\nistrative"
        result = repair_hyphenation(text)
        assert "regulation" in result
        assert "administrative" in result


# ── normalize_page_text ─────────────────────────────────────────────────


class TestNormalizePageText:
    """Tests for normalize_page_text full pipeline."""

    def test_full_pipeline(self):
        """All three normalisation steps are applied."""
        pages = [
            PageBlock(
                page_number=1,
                text=(
                    "1 CFR Ch. I (1-1-2024 Edition)\n"
                    "The regu-\nlation applies\n"
                    "to all entities.\n"
                    "42"
                ),
            ),
        ]
        result = normalize_page_text(pages)
        assert len(result) == 1
        page = result[0]
        # CFR header removed
        assert "CFR Ch." not in page.text
        # Page number removed
        assert "\n42" not in page.text
        # Hyphenation repaired
        assert "regulation" in page.text
        # Wrapped lines merged
        assert "applies to all entities." in page.text

    def test_multiple_pages(self):
        """Pipeline works across multiple pages independently."""
        pages = [
            PageBlock(page_number=1, text="First page content."),
            PageBlock(page_number=2, text="Second page content."),
        ]
        result = normalize_page_text(pages)
        assert len(result) == 2
        assert result[0].page_number == 1
        assert result[1].page_number == 2
