"""Tests for heading_rules regex patterns and hierarchy."""

from __future__ import annotations

import pytest

from src.infrastructure.parsing.heading_rules import (
    APPENDIX_RE,
    AUTHORITY_RE,
    CFR_HEADER_RE,
    CHAPTER_RE,
    HEADING_HIERARCHY,
    HeadingLevel,
    PAGE_NUMBER_RE,
    PARAGRAPH_RE,
    PART_RE,
    RESERVED_RE,
    RUNNING_AGENCY_RE,
    RUNNING_SECTION_RE,
    SECTION_RE,
    SOURCE_RE,
    SUBCHAPTER_RE,
    SUBPART_RE,
    SUBTITLE_RE,
    TITLE_RE,
    TOC_HEADER_RE,
    TOC_LINE_RE,
)


class TestPartRE:
    """Tests for PART_RE pattern."""

    @pytest.mark.parametrize(
        "text,expected_number,expected_name",
        [
            ("PART 1—DEFINITIONS", "1", "DEFINITIONS"),
            ("PART 25—UNIQUE ENTITY IDENTIFIER", "25", "UNIQUE ENTITY IDENTIFIER"),
            ("PART 100-GENERAL PROVISIONS", "100", "GENERAL PROVISIONS"),
            ("  PART 3 – SCOPE", "3", "SCOPE"),
            ("PART 42: STANDARDS", "42", "STANDARDS"),
            ("PART 7. PROCEDURES", "7", "PROCEDURES"),
        ],
    )
    def test_matches(self, text, expected_number, expected_name):
        m = PART_RE.match(text)
        assert m is not None
        assert m.group(1) == expected_number
        assert m.group(2).strip() == expected_name

    @pytest.mark.parametrize(
        "text",
        [
            "PARTIAL 1—DEFINITIONS",
            "This is about PART 1",
            "Subpart A—General",
            "",
        ],
    )
    def test_no_match(self, text):
        assert PART_RE.match(text) is None


class TestSectionRE:
    """Tests for SECTION_RE pattern."""

    @pytest.mark.parametrize(
        "text,expected_number,expected_name",
        [
            ("§ 1.1 Definitions.", "1.1", "Definitions."),
            ("§ 25.100 Purpose of this part.", "25.100", "Purpose of this part."),
            ("§ 3.5.2 Subsection detail.", "3.5.2", "Subsection detail."),
            ("§1.1 Definitions.", "1.1", "Definitions."),
        ],
    )
    def test_matches(self, text, expected_number, expected_name):
        m = SECTION_RE.match(text)
        assert m is not None
        assert m.group(1) == expected_number
        assert m.group(2).strip() == expected_name

    @pytest.mark.parametrize(
        "text",
        [
            "Section 1.1 Definitions",
            "1.1 Definitions",
            "",
        ],
    )
    def test_no_match(self, text):
        assert SECTION_RE.match(text) is None


class TestSubpartRE:
    """Tests for SUBPART_RE pattern."""

    @pytest.mark.parametrize(
        "text,label,name",
        [
            ("Subpart A—General", "A", "General"),
            ("SUBPART B—SPECIFIC RULES", "B", "SPECIFIC RULES"),
            ("Subpart C - Procedures", "C", "Procedures"),
        ],
    )
    def test_matches(self, text, label, name):
        m = SUBPART_RE.match(text)
        assert m is not None
        assert m.group(1) == label
        assert m.group(2).strip() == name

    def test_no_match(self):
        assert SUBPART_RE.match("PART 1—DEFINITIONS") is None


class TestSubchapterRE:
    """Tests for SUBCHAPTER_RE pattern."""

    @pytest.mark.parametrize(
        "text,label,name",
        [
            ("SUBCHAPTER A—GENERAL", "A", "GENERAL"),
            ("Subchapter B—Specific", "B", "Specific"),
            ("SUBCHAPTER C - PROCEDURES", "C", "PROCEDURES"),
        ],
    )
    def test_matches(self, text, label, name):
        m = SUBCHAPTER_RE.match(text)
        assert m is not None
        assert m.group(1) == label
        assert m.group(2).strip() == name

    def test_no_match(self):
        assert SUBCHAPTER_RE.match("CHAPTER I—ADMIN") is None


class TestAppendixRE:
    """Tests for APPENDIX_RE pattern."""

    @pytest.mark.parametrize(
        "text,label",
        [
            ("APPENDIX A TO PART 25—AWARD TERM", "A"),
            ("Appendix B TO PART 10—TABLES", "B"),
            ("APPENDIX C1 EXTRA DATA", "C1"),
        ],
    )
    def test_matches(self, text, label):
        m = APPENDIX_RE.match(text)
        assert m is not None
        assert m.group(1) == label

    def test_no_match(self):
        assert APPENDIX_RE.match("PART 1—DEFINITIONS") is None


class TestReservedRE:
    """Tests for RESERVED_RE pattern."""

    @pytest.mark.parametrize(
        "text",
        [
            "[RESERVED]",
            "§ 1.5 [RESERVED]",
            "  [Reserved]",
            "§ 2.3 [reserved]",
        ],
    )
    def test_matches(self, text):
        assert RESERVED_RE.match(text) is not None

    @pytest.mark.parametrize(
        "text",
        [
            "PART 1—DEFINITIONS",
            "This is reserved for later",
            "",
        ],
    )
    def test_no_match(self, text):
        assert RESERVED_RE.match(text) is None


class TestAuthorityRE:
    """Tests for AUTHORITY_RE pattern."""

    @pytest.mark.parametrize(
        "text",
        [
            "AUTHORITY: 44 U.S.C. 1506",
            "Authority: 5 U.S.C. 301",
            "  AUTHORITY: some text",
        ],
    )
    def test_matches(self, text):
        assert AUTHORITY_RE.match(text) is not None

    def test_no_match(self):
        assert AUTHORITY_RE.match("The authority is granted") is None


class TestSourceRE:
    """Tests for SOURCE_RE pattern."""

    @pytest.mark.parametrize(
        "text",
        [
            "SOURCE: 37 FR 23603",
            "Source: 50 FR 12345",
            "  SOURCE: amended at 60 FR 999",
        ],
    )
    def test_matches(self, text):
        assert SOURCE_RE.match(text) is not None

    def test_no_match(self):
        assert SOURCE_RE.match("The source of the data") is None


class TestCFRHeaderRE:
    """Tests for CFR_HEADER_RE pattern."""

    @pytest.mark.parametrize(
        "text",
        [
            "1 CFR Ch. I (1–1–23 Edition)",
            "48 CFR Ch. XIV (10–1–22 Edition)",
            "  2 CFR Ch. II (1-1-24 Edition)",
        ],
    )
    def test_matches(self, text):
        assert CFR_HEADER_RE.match(text) is not None

    @pytest.mark.parametrize(
        "text",
        [
            "1 CFR Part 1",
            "This is about CFR",
            "",
        ],
    )
    def test_no_match(self, text):
        assert CFR_HEADER_RE.match(text) is None


class TestPageNumberRE:
    """Tests for PAGE_NUMBER_RE pattern."""

    @pytest.mark.parametrize("text", ["1", "42", "  100  ", "99999"])
    def test_matches(self, text):
        assert PAGE_NUMBER_RE.match(text) is not None

    @pytest.mark.parametrize("text", ["Page 1", "123456", "abc", ""])
    def test_no_match(self, text):
        assert PAGE_NUMBER_RE.match(text) is None


class TestTitleRE:
    """Tests for TITLE_RE pattern."""

    def test_matches(self):
        m = TITLE_RE.match("TITLE 1—GENERAL PROVISIONS")
        assert m is not None
        assert m.group(1) == "1"
        assert m.group(2).strip() == "GENERAL PROVISIONS"

    def test_no_match(self):
        assert TITLE_RE.match("PART 1—DEFINITIONS") is None


class TestSubtitleRE:
    """Tests for SUBTITLE_RE pattern."""

    def test_matches(self):
        m = SUBTITLE_RE.match("SUBTITLE A—OFFICE OF MANAGEMENT")
        assert m is not None
        assert m.group(1) == "A"

    def test_no_match(self):
        assert SUBTITLE_RE.match("TITLE 1—GENERAL") is None


class TestChapterRE:
    """Tests for CHAPTER_RE pattern."""

    def test_matches_roman(self):
        m = CHAPTER_RE.match("CHAPTER I—ADMIN COMMITTEE")
        assert m is not None
        assert m.group(1) == "I"

    def test_matches_arabic(self):
        m = CHAPTER_RE.match("CHAPTER 1—ADMIN COMMITTEE")
        assert m is not None
        assert m.group(1) == "1"

    def test_no_match(self):
        assert CHAPTER_RE.match("SUBCHAPTER A—GENERAL") is None


class TestParagraphRE:
    """Tests for PARAGRAPH_RE pattern."""

    @pytest.mark.parametrize("text", ["(a) First item", "(1) Numbered", "(iv) Roman"])
    def test_matches(self, text):
        assert PARAGRAPH_RE.match(text) is not None

    def test_no_match(self):
        assert PARAGRAPH_RE.match("Regular text") is None


class TestRunningSectionRE:
    """Tests for RUNNING_SECTION_RE."""

    @pytest.mark.parametrize("text", ["§ 2.3", "  § 10.100  "])
    def test_matches(self, text):
        assert RUNNING_SECTION_RE.match(text) is not None

    def test_no_match_with_text(self):
        assert RUNNING_SECTION_RE.match("§ 2.3 Definitions.") is None


class TestRunningAgencyRE:
    """Tests for RUNNING_AGENCY_RE."""

    def test_matches(self):
        assert (
            RUNNING_AGENCY_RE.match("Admin. Comm. of the Federal Register § 3.3")
            is not None
        )

    def test_no_match_short(self):
        assert RUNNING_AGENCY_RE.match("short § 3.3") is None


class TestTOCPatterns:
    """Tests for TOC_LINE_RE and TOC_HEADER_RE."""

    def test_toc_header_matches(self):
        assert TOC_HEADER_RE.match("TABLE OF CONTENTS") is not None
        assert TOC_HEADER_RE.match("  Contents  ") is not None

    def test_toc_header_no_match(self):
        assert TOC_HEADER_RE.match("PART 1—DEFINITIONS") is None

    def test_toc_line_matches(self):
        assert TOC_LINE_RE.match("§ 1.1  Definitions  1") is not None

    def test_toc_line_no_match(self):
        assert TOC_LINE_RE.match("Regular text paragraph") is None


class TestHeadingHierarchy:
    """Tests for HEADING_HIERARCHY ordering."""

    def test_root_is_lowest_number(self):
        assert HEADING_HIERARCHY[HeadingLevel.ROOT] == 0

    def test_body_is_highest_number(self):
        assert HEADING_HIERARCHY[HeadingLevel.BODY] == 11

    def test_part_before_section(self):
        assert (
            HEADING_HIERARCHY[HeadingLevel.PART]
            < HEADING_HIERARCHY[HeadingLevel.SECTION]
        )

    def test_section_before_paragraph(self):
        assert (
            HEADING_HIERARCHY[HeadingLevel.SECTION]
            < HEADING_HIERARCHY[HeadingLevel.PARAGRAPH]
        )

    def test_all_levels_present(self):
        for level in HeadingLevel:
            assert level in HEADING_HIERARCHY
