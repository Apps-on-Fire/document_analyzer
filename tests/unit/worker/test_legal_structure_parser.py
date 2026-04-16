"""Tests for the legal structure parser."""

from __future__ import annotations

import pytest

from src.domain.models.legal_node import LegalNode
from src.domain.ports.text_extractor import PageBlock
from src.infrastructure.parsing.heading_rules import HeadingLevel
from src.infrastructure.parsing.legal_structure_parser import (
    _append_body_text,
    _clean_page_text,
    _create_heading_node,
    _find_parent_for,
    _is_running_header,
    _is_toc_block,
    _make_root,
    _merge_wrapped_lines,
    _process_page_lines,
    _repair_hyphenation,
    _strip_page_artifacts,
    parse,
)


# ── _is_running_header ──────────────────────────────────────────────────


class TestIsRunningHeader:
    """Tests for the _is_running_header helper."""

    def test_cfr_header_detected(self):
        """CFR edition header lines are running headers."""
        assert _is_running_header("1 CFR Ch. I (1-1-2024 Edition)") is True

    def test_section_reference_detected(self):
        """Standalone section references are running headers."""
        assert _is_running_header("§ 2.3") is True

    def test_agency_header_detected(self):
        """Agency running headers with section references are detected."""
        assert _is_running_header("Admin. Comm. of the Federal Register § 3.3") is True

    def test_page_number_detected(self):
        """Standalone page numbers are running headers."""
        assert _is_running_header("  42  ") is True

    def test_normal_text_returns_false(self):
        """Regular body text is not a running header."""
        assert _is_running_header("This is normal legal text.") is False

    def test_empty_line_returns_false(self):
        """Empty or whitespace-only lines are not running headers."""
        assert _is_running_header("") is False
        assert _is_running_header("   ") is False


# ── _strip_page_artifacts ───────────────────────────────────────────────


class TestStripPageArtifacts:
    """Tests for the _strip_page_artifacts helper."""

    def test_removes_header_from_top(self):
        """Headers at the top of the page are stripped."""
        text = "§ 2.3\nActual content here.\nMore content."
        result = _strip_page_artifacts(text)
        assert "§ 2.3" not in result
        assert "Actual content here." in result

    def test_removes_footer_from_bottom(self):
        """Page numbers at the bottom are stripped."""
        text = "Content line one.\nContent line two.\n42"
        result = _strip_page_artifacts(text)
        assert "42" not in result
        assert "Content line one." in result

    def test_no_artifacts(self):
        """Pages without artifacts pass through unchanged."""
        text = "First line of text.\nSecond line of text.\nThird line."
        result = _strip_page_artifacts(text)
        assert result == text

    def test_all_header_lines(self):
        """When top lines are all headers, they are all stripped."""
        text = "§ 2.3\n42\nActual content.\nBody text."
        result = _strip_page_artifacts(text)
        assert "Actual content." in result


# ── _is_toc_block ───────────────────────────────────────────────────────


class TestIsTocBlock:
    """Tests for the _is_toc_block helper."""

    def test_above_threshold(self):
        """Lines matching TOC pattern above 50% are detected as TOC."""
        lines = [
            "§ 1.1  Definitions  1",
            "§ 1.2  Scope  3",
            "§ 1.3  Authority  5",
        ]
        assert _is_toc_block(lines) is True

    def test_below_threshold(self):
        """Lines below 50% TOC pattern are not detected."""
        lines = [
            "This is regular text.",
            "§ 1.1  Definitions  1",
            "More regular text.",
            "Even more text.",
            "Still more text.",
        ]
        assert _is_toc_block(lines) is False

    def test_empty_list(self):
        """Empty list returns False."""
        assert _is_toc_block([]) is False


# ── _merge_wrapped_lines ────────────────────────────────────────────────


class TestMergeWrappedLines:
    """Tests for the _merge_wrapped_lines helper."""

    def test_continuation_merging(self):
        """Lines lacking terminal punctuation merge with lowercase continuations."""
        text = "The regulation\napplies to all entities."
        result = _merge_wrapped_lines(text)
        assert result == "The regulation applies to all entities."

    def test_paragraph_markers_preserved(self):
        """Paragraph markers like (a) start new lines."""
        text = "Some heading\n(a) First paragraph."
        result = _merge_wrapped_lines(text)
        assert "(a) First paragraph." in result
        lines = result.split("\n")
        assert any("(a)" in line for line in lines)

    def test_empty_lines_preserved(self):
        """Blank lines remain as empty strings in output."""
        text = "First paragraph.\n\nSecond paragraph."
        result = _merge_wrapped_lines(text)
        assert "\n\n" in result

    def test_no_merge_after_period(self):
        """Lines ending with period do not merge with the next."""
        text = "This is done.\nNext sentence starts here."
        result = _merge_wrapped_lines(text)
        assert "This is done." in result
        assert "Next sentence starts here." in result
        assert result.count("\n") >= 1


# ── _repair_hyphenation ────────────────────────────────────────────────


class TestRepairHyphenation:
    """Tests for the _repair_hyphenation helper."""

    def test_fixes_hyphenated_word(self):
        """Hyphen at end of line followed by continuation is joined."""
        text = "regu-\nlation"
        assert _repair_hyphenation(text) == "regulation"

    def test_no_false_positive(self):
        """Hyphens not at line boundaries are preserved."""
        text = "well-known regulation"
        assert _repair_hyphenation(text) == "well-known regulation"


# ── _clean_page_text ────────────────────────────────────────────────────


class TestCleanPageText:
    """Tests for _clean_page_text which applies all steps."""

    def test_all_steps_applied(self):
        """Cleaning strips artifacts, repairs hyphenation, merges lines."""
        page = PageBlock(
            page_number=1,
            text="§ 2.3\nThe regu-\nlation applies\nto all entities.\n42",
        )
        result = _clean_page_text(page)
        # Hyphenation repaired
        assert "regu-" not in result
        assert "regulation" in result
        # Page number stripped
        assert result.strip().endswith("entities.")


# ── _make_root ──────────────────────────────────────────────────────────


class TestMakeRoot:
    """Tests for the _make_root factory."""

    def test_with_pages(self):
        """Root node uses first and last page numbers."""
        pages = [
            PageBlock(page_number=1, text="A"),
            PageBlock(page_number=5, text="B"),
        ]
        root = _make_root(pages, "doc-1")
        assert root.heading_level == HeadingLevel.ROOT
        assert root.page_start == 1
        assert root.page_end == 5
        assert "doc-1" in root.title

    def test_empty_pages(self):
        """Root node with empty pages list uses 0 for page range."""
        root = _make_root([], "doc-empty")
        assert root.page_start == 0
        assert root.page_end == 0


# ── _append_body_text ───────────────────────────────────────────────────


class TestAppendBodyText:
    """Tests for the _append_body_text helper."""

    def test_first_text(self):
        """First text assignment sets text directly."""
        node = LegalNode(heading_level=HeadingLevel.SECTION, title="Test")
        _append_body_text(node, "First line.", 1)
        assert node.text == "First line."
        assert node.page_end == 1

    def test_append_with_newline(self):
        """Subsequent text is appended with a newline separator."""
        node = LegalNode(
            heading_level=HeadingLevel.SECTION, title="Test", text="Existing."
        )
        _append_body_text(node, "More text.", 3)
        assert node.text == "Existing.\nMore text."
        assert node.page_end == 3


# ── _find_parent_for ────────────────────────────────────────────────────


class TestFindParentFor:
    """Tests for the _find_parent_for hierarchy walker."""

    def test_walks_up_to_correct_parent(self):
        """A SECTION finds its PART parent, not another SECTION."""
        root = LegalNode(heading_level=HeadingLevel.ROOT, title="root")
        part = LegalNode(heading_level=HeadingLevel.PART, title="Part 1")
        sec = LegalNode(heading_level=HeadingLevel.SECTION, title="Sec 1")
        root.add_child(part)
        part.add_child(sec)

        parent = _find_parent_for(HeadingLevel.SECTION, sec, root)
        assert parent is part

    def test_returns_root_when_no_higher_parent(self):
        """Falls back to root when no suitable higher parent exists."""
        root = LegalNode(heading_level=HeadingLevel.ROOT, title="root")
        parent = _find_parent_for(HeadingLevel.PART, root, root)
        assert parent is root


# ── _create_heading_node ────────────────────────────────────────────────


class TestCreateHeadingNode:
    """Tests for the _create_heading_node factory."""

    def test_metadata_extraction(self):
        """Node is created with correct metadata from the dict."""
        metadata = {
            "section_number": "1.1",
            "part_number": "1",
            "subpart_label": "A",
            "appendix_label": "B",
        }
        node = _create_heading_node(
            HeadingLevel.SECTION, "§ 1.1 Definitions.", metadata, 3
        )
        assert node.heading_level == HeadingLevel.SECTION
        assert node.title == "§ 1.1 Definitions."
        assert node.section_number == "1.1"
        assert node.part_number == "1"
        assert node.subpart_label == "A"
        assert node.appendix_label == "B"
        assert node.page_start == 3
        assert node.page_end == 3


# ── _process_page_lines ────────────────────────────────────────────────


class TestProcessPageLines:
    """Tests for the _process_page_lines state machine."""

    def test_line_classification_and_tree_attachment(self):
        """Lines are classified and attached to the tree."""
        root = LegalNode(heading_level=HeadingLevel.ROOT, title="root")
        lines = [
            "PART 1—DEFINITIONS",
            "§ 1.1 Definitions.",
            "As used in this chapter, the term Director means the head.",
        ]
        current, is_toc = _process_page_lines(lines, 1, root, root, False)
        # current should be section node
        assert current.heading_level == HeadingLevel.SECTION
        assert len(root.children) == 1  # PART
        part = root.children[0]
        assert part.heading_level == HeadingLevel.PART
        assert len(part.children) == 1  # SECTION

    def test_toc_handling(self):
        """TOC header sets toc mode, TOC lines are skipped."""
        root = LegalNode(heading_level=HeadingLevel.ROOT, title="root")
        lines = [
            "TABLE OF CONTENTS",
            "§ 1.1  Definitions  1",
            "Real content starts here.",
        ]
        current, is_toc = _process_page_lines(lines, 1, root, root, False)
        # TOC header sets is_in_toc, TOC line is skipped,
        # then "Real content" exits TOC mode and is treated as body
        assert current.text is not None or current is root

    def test_empty_lines_skipped(self):
        """Empty lines are silently skipped."""
        root = LegalNode(heading_level=HeadingLevel.ROOT, title="root")
        current, is_toc = _process_page_lines(["", "   ", ""], 1, root, root, False)
        assert current is root
        assert len(root.children) == 0


# ── parse (integration) ────────────────────────────────────────────────


class TestParse:
    """Integration tests for the top-level parse function."""

    def test_realistic_cfr_text(self):
        """Parse realistic CFR text and verify tree structure."""
        pages = [
            PageBlock(
                page_number=1,
                text=(
                    "PART 1—DEFINITIONS\n\n"
                    "§ 1.1 Definitions.\n"
                    "As used in this chapter, the term Director means the head.\n\n"
                    "§ 1.2 Scope.\n"
                    "This part applies to all entities."
                ),
            ),
        ]
        root = parse(pages, "test-doc")
        assert root.heading_level == HeadingLevel.ROOT
        assert len(root.children) == 1

        part = root.children[0]
        assert part.heading_level == HeadingLevel.PART
        assert part.part_number == "1"
        assert len(part.children) == 2

        sec1 = part.children[0]
        assert sec1.heading_level == HeadingLevel.SECTION
        assert sec1.section_number == "1.1"
        assert "Director" in sec1.text

        sec2 = part.children[1]
        assert sec2.heading_level == HeadingLevel.SECTION
        assert sec2.section_number == "1.2"
        assert "entities" in sec2.text

    def test_empty_pages(self):
        """Parsing empty page list produces root with no children."""
        root = parse([], "empty-doc")
        assert root.heading_level == HeadingLevel.ROOT
        assert len(root.children) == 0

    def test_multi_page(self, sample_page_blocks):
        """Parse multiple pages and verify multi-part tree."""
        root = parse(sample_page_blocks, "multi-doc")
        assert root.heading_level == HeadingLevel.ROOT
        assert len(root.children) >= 2  # PART 1 and PART 2

    def test_toc_page_skipped(self):
        """A page that is mostly TOC lines is skipped entirely."""
        pages = [
            PageBlock(
                page_number=1,
                text=(
                    "§ 1.1  Definitions  1\n"
                    "§ 1.2  Scope  3\n"
                    "§ 1.3  Authority  5\n"
                    "§ 1.4  Purpose  7\n"
                ),
            ),
        ]
        root = parse(pages, "toc-doc")
        # All lines match TOC pattern, so page is skipped
        assert len(root.children) == 0
