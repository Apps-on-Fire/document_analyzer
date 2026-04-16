"""Tests for nextlex_shared.enums — domain enumerations."""

import pytest

from nextlex_shared.enums import AnswerStatus, HeadingLevel, IngestionStatus


# ── IngestionStatus ──────────────────────────────────────────────────────────


class TestIngestionStatus:
    """Tests for IngestionStatus enum."""

    def test_values(self):
        """All four values are present."""
        assert IngestionStatus.PENDING.value == "pending"
        assert IngestionStatus.IN_PROGRESS.value == "in_progress"
        assert IngestionStatus.COMPLETED.value == "completed"
        assert IngestionStatus.FAILED.value == "failed"

    def test_member_count(self):
        """Exactly four members exist."""
        assert len(IngestionStatus) == 4

    def test_string_comparison(self):
        """Members compare equal to their string values (str mixin)."""
        assert IngestionStatus.PENDING == "pending"
        assert IngestionStatus.FAILED == "failed"

    def test_iteration(self):
        """Iteration yields all members."""
        names = [m.name for m in IngestionStatus]
        assert names == ["PENDING", "IN_PROGRESS", "COMPLETED", "FAILED"]

    def test_lookup_by_value(self):
        """Can construct from string value."""
        assert IngestionStatus("in_progress") is IngestionStatus.IN_PROGRESS


# ── AnswerStatus ─────────────────────────────────────────────────────────────


class TestAnswerStatus:
    """Tests for AnswerStatus enum."""

    @pytest.mark.parametrize(
        "member, value",
        [
            (AnswerStatus.SUCCESS, "success"),
            (AnswerStatus.INSUFFICIENT_EVIDENCE, "insufficient_evidence"),
            (AnswerStatus.AMBIGUOUS_QUESTION, "ambiguous_question"),
            (AnswerStatus.CONFLICTING_SOURCES, "conflicting_sources"),
        ],
    )
    def test_all_values(self, member, value):
        """Each member has the expected string value."""
        assert member.value == value
        assert member == value

    def test_member_count(self):
        """Exactly four members exist."""
        assert len(AnswerStatus) == 4


# ── HeadingLevel ─────────────────────────────────────────────────────────────


class TestHeadingLevel:
    """Tests for HeadingLevel enum."""

    EXPECTED_MEMBERS = [
        ("TITLE", "title"),
        ("SUBTITLE", "subtitle"),
        ("CHAPTER", "chapter"),
        ("SUBCHAPTER", "subchapter"),
        ("PART", "part"),
        ("SUBPART", "subpart"),
        ("APPENDIX", "appendix"),
        ("SECTION", "section"),
        ("PARAGRAPH", "paragraph"),
        ("BODY", "body"),
        ("RESERVED", "reserved"),
        ("AUTHORITY", "authority"),
        ("SOURCE", "source"),
        ("TOC", "toc"),
    ]

    def test_member_count(self):
        """Exactly 14 members exist."""
        assert len(HeadingLevel) == 14

    @pytest.mark.parametrize("name, value", EXPECTED_MEMBERS)
    def test_name_value_pair(self, name, value):
        """Each member name maps to the correct value."""
        member = HeadingLevel[name]
        assert member.value == value

    @pytest.mark.parametrize("name, value", EXPECTED_MEMBERS)
    def test_string_equality(self, name, value):
        """Members compare equal to plain strings (str mixin)."""
        assert HeadingLevel[name] == value

    def test_lookup_by_value(self):
        """Can construct from string value."""
        assert HeadingLevel("appendix") is HeadingLevel.APPENDIX
