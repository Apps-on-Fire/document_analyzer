"""Tests for domain model dataclasses."""

from src.domain.models.answer import GroundedAnswer
from src.domain.models.evidence import EvidenceChunk
from src.domain.models.query import LegalQuery


class TestLegalQuery:
    """Tests for LegalQuery dataclass."""

    def test_creation_with_defaults(self):
        """Verify default values for optional fields."""
        query = LegalQuery(question="What is X?", query_id="q-1")
        assert query.question == "What is X?"
        assert query.query_id == "q-1"
        assert query.title_filter is None
        assert query.part_filter is None
        assert query.top_k == 10

    def test_creation_with_all_fields(self):
        """Verify all fields can be set explicitly."""
        query = LegalQuery(
            question="What is Y?",
            query_id="q-2",
            title_filter=14,
            part_filter="25",
            top_k=5,
        )
        assert query.title_filter == 14
        assert query.part_filter == "25"
        assert query.top_k == 5

    def test_optional_title_filter(self):
        """Title filter accepts None and int."""
        assert (
            LegalQuery(question="q", query_id="1", title_filter=None).title_filter
            is None
        )
        assert (
            LegalQuery(question="q", query_id="1", title_filter=42).title_filter == 42
        )

    def test_optional_part_filter(self):
        """Part filter accepts None and str."""
        assert (
            LegalQuery(question="q", query_id="1", part_filter=None).part_filter is None
        )
        assert (
            LegalQuery(question="q", query_id="1", part_filter="91").part_filter == "91"
        )


class TestEvidenceChunk:
    """Tests for EvidenceChunk dataclass."""

    def test_all_fields(self):
        """Verify every field is stored correctly."""
        chunk = EvidenceChunk(
            chunk_id="c-1",
            citation_label="14 CFR 25.205",
            text="body text",
            parent_section_id="sec-1",
            score=0.95,
            metadata={"title": 14},
        )
        assert chunk.chunk_id == "c-1"
        assert chunk.citation_label == "14 CFR 25.205"
        assert chunk.text == "body text"
        assert chunk.parent_section_id == "sec-1"
        assert chunk.score == 0.95
        assert chunk.metadata == {"title": 14}


class TestGroundedAnswer:
    """Tests for GroundedAnswer dataclass."""

    def test_all_fields(self, single_evidence):
        """Verify construction with evidence_used list."""
        answer = GroundedAnswer(
            status="success",
            answer_markdown="The answer is 42.",
            citations=[{"chunk_id": "chunk-1", "citation_label": "label"}],
            limitations=["limit-1"],
            reasoning_summary="Reasoning.",
            query_id="q-1",
            evidence_used=[single_evidence],
        )
        assert answer.status == "success"
        assert answer.answer_markdown == "The answer is 42."
        assert len(answer.citations) == 1
        assert answer.limitations == ["limit-1"]
        assert answer.reasoning_summary == "Reasoning."
        assert answer.query_id == "q-1"
        assert len(answer.evidence_used) == 1
        assert answer.evidence_used[0].chunk_id == "chunk-1"

    def test_empty_evidence_list(self):
        """GroundedAnswer can hold an empty evidence list."""
        answer = GroundedAnswer(
            status="insufficient_evidence",
            answer_markdown="No data.",
            citations=[],
            limitations=[],
            reasoning_summary="",
            query_id="q-2",
            evidence_used=[],
        )
        assert answer.evidence_used == []
        assert answer.citations == []
