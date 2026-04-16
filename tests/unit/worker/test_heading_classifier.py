"""Tests for heading_classifier.classify_line function."""

from __future__ import annotations

import pytest

from src.infrastructure.parsing.heading_classifier import classify_line
from src.infrastructure.parsing.heading_rules import HeadingLevel


class TestClassifyLineEmpty:
    """Empty and whitespace-only lines."""

    @pytest.mark.parametrize("line", ["", "   ", "\t"])
    def test_empty_returns_body(self, line):
        level, meta = classify_line(line)
        assert level == HeadingLevel.BODY
        assert meta == {}


class TestClassifyLinePart:
    """PART heading detection."""

    @pytest.mark.parametrize(
        "line,expected_number",
        [
            ("PART 1—DEFINITIONS", "1"),
            ("PART 25—UNIQUE ENTITY IDENTIFIER", "25"),
            ("  PART 100-GENERAL PROVISIONS  ", "100"),
        ],
    )
    def test_part(self, line, expected_number):
        level, meta = classify_line(line)
        assert level == HeadingLevel.PART
        assert meta["part_number"] == expected_number
        assert "part_name" in meta


class TestClassifyLineSection:
    """SECTION heading detection."""

    @pytest.mark.parametrize(
        "line,expected_number",
        [
            ("§ 1.1 Definitions.", "1.1"),
            ("§ 25.100 Purpose of this part.", "25.100"),
        ],
    )
    def test_section(self, line, expected_number):
        level, meta = classify_line(line)
        assert level == HeadingLevel.SECTION
        assert meta["section_number"] == expected_number
        assert "section_name" in meta


class TestClassifyLineSubpart:
    """SUBPART heading detection."""

    def test_subpart(self):
        level, meta = classify_line("Subpart A—General")
        assert level == HeadingLevel.SUBPART
        assert meta["subpart_label"] == "A"
        assert meta["subpart_name"] == "General"


class TestClassifyLineSubchapter:
    """SUBCHAPTER heading detection."""

    def test_subchapter(self):
        level, meta = classify_line("SUBCHAPTER A—GENERAL")
        assert level == HeadingLevel.SUBCHAPTER
        assert meta["subchapter_label"] == "A"
        assert meta["subchapter_name"] == "GENERAL"


class TestClassifyLineTitle:
    """TITLE heading detection."""

    def test_title(self):
        level, meta = classify_line("TITLE 1—GENERAL PROVISIONS")
        assert level == HeadingLevel.TITLE
        assert meta["title_number"] == "1"


class TestClassifyLineSubtitle:
    """SUBTITLE heading detection."""

    def test_subtitle(self):
        level, meta = classify_line("SUBTITLE A—OFFICE OF MANAGEMENT")
        assert level == HeadingLevel.SUBTITLE
        assert meta["subtitle_label"] == "A"


class TestClassifyLineChapter:
    """CHAPTER heading detection."""

    def test_chapter(self):
        level, meta = classify_line("CHAPTER I—ADMIN COMMITTEE")
        assert level == HeadingLevel.CHAPTER
        assert meta["chapter_number"] == "I"


class TestClassifyLineAppendix:
    """APPENDIX heading detection."""

    def test_appendix(self):
        level, meta = classify_line("APPENDIX A TO PART 25—AWARD TERM")
        assert level == HeadingLevel.APPENDIX
        assert meta["appendix_label"] == "A"


class TestClassifyLineReserved:
    """RESERVED marker detection."""

    @pytest.mark.parametrize(
        "line",
        [
            "[RESERVED]",
            "§ 1.5 [RESERVED]",
            "  [Reserved]  ",
        ],
    )
    def test_reserved(self, line):
        level, meta = classify_line(line)
        assert level == HeadingLevel.RESERVED
        assert meta["reserved"] == "true"


class TestClassifyLineAuthority:
    """AUTHORITY block detection."""

    def test_authority(self):
        level, meta = classify_line("AUTHORITY: 44 U.S.C. 1506")
        assert level == HeadingLevel.AUTHORITY
        assert "authority_text" in meta


class TestClassifyLineSource:
    """SOURCE block detection."""

    def test_source(self):
        level, meta = classify_line("SOURCE: 37 FR 23603")
        assert level == HeadingLevel.SOURCE
        assert "source_text" in meta


class TestClassifyLineParagraphMarker:
    """Paragraph markers treated as BODY with metadata."""

    @pytest.mark.parametrize(
        "line,expected_marker",
        [
            ("(a) Federal agencies.", "a"),
            ("(1) Numbered item.", "1"),
            ("(iv) Roman numeral.", "iv"),
        ],
    )
    def test_paragraph_marker(self, line, expected_marker):
        level, meta = classify_line(line)
        assert level == HeadingLevel.BODY
        assert meta["paragraph_marker"] == expected_marker


class TestClassifyLineBody:
    """Plain body text returns BODY with empty metadata."""

    @pytest.mark.parametrize(
        "line",
        [
            "As used in this chapter, the term Director means the head.",
            "The purpose of this part is to establish standards.",
            "any ordinary text here",
        ],
    )
    def test_body(self, line):
        level, meta = classify_line(line)
        assert level == HeadingLevel.BODY
        assert meta == {}
