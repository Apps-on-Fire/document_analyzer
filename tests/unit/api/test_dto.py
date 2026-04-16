"""Tests for Pydantic DTO models."""

import pytest
from pydantic import ValidationError

from src.application.dto.answer_dto import ParsedLLMResponse, RawLLMCitation
from src.application.dto.query_dto import (
    AnswerResponse,
    EvidenceChunkDTO,
    FeedbackRequest,
    FeedbackResponse,
    QueryRequest,
)


class TestQueryRequest:
    """Tests for QueryRequest Pydantic model."""

    def test_defaults(self):
        """Only question is required; others have defaults."""
        req = QueryRequest(question="What is X?")
        assert req.question == "What is X?"
        assert req.title_filter is None
        assert req.part_filter is None
        assert req.top_k == 10

    def test_all_fields(self):
        """All optional fields can be set."""
        req = QueryRequest(
            question="What is Y?",
            title_filter=14,
            part_filter="25",
            top_k=5,
        )
        assert req.title_filter == 14
        assert req.part_filter == "25"
        assert req.top_k == 5

    def test_missing_question_raises(self):
        """Omitting question raises validation error."""
        with pytest.raises(ValidationError):
            QueryRequest()

    def test_serialization_round_trip(self):
        """Model can be serialized to dict and back."""
        req = QueryRequest(question="Test?", title_filter=7)
        serialized = req.model_dump()
        assert serialized["question"] == "Test?"
        assert serialized["title_filter"] == 7
        restored = QueryRequest(**serialized)
        assert restored == req


class TestAnswerResponse:
    """Tests for AnswerResponse Pydantic model."""

    def test_full_construction(self):
        """Build a complete AnswerResponse."""
        resp = AnswerResponse(
            status="success",
            answer_markdown="Answer text.",
            citations=[{"chunk_id": "c1", "citation_label": "lbl"}],
            limitations=["lim1"],
            reasoning_summary="reason",
            query_id="q-1",
            evidence_chunks=[
                EvidenceChunkDTO(
                    chunk_id="c1",
                    citation_label="lbl",
                    text="txt",
                    parent_section_id="s1",
                    score=0.9,
                    metadata={"k": "v"},
                )
            ],
        )
        assert resp.status == "success"
        assert len(resp.evidence_chunks) == 1
        assert resp.evidence_chunks[0].chunk_id == "c1"

    def test_serialization(self):
        """JSON serialization produces expected keys."""
        resp = AnswerResponse(
            status="success",
            answer_markdown="A.",
            citations=[],
            limitations=[],
            reasoning_summary="R.",
            query_id="q-1",
            evidence_chunks=[],
        )
        serialized = resp.model_dump()
        assert set(serialized.keys()) == {
            "status",
            "answer_markdown",
            "citations",
            "limitations",
            "reasoning_summary",
            "query_id",
            "evidence_chunks",
        }


class TestFeedbackRequest:
    """Tests for FeedbackRequest Pydantic model."""

    def test_required_fields(self):
        """All fields except comment are required."""
        req = FeedbackRequest(
            query_id="q-1",
            question="What?",
            answer_status="success",
            is_useful=True,
            is_grounded=True,
        )
        assert req.comment == ""

    def test_with_comment(self):
        """Comment can be provided."""
        req = FeedbackRequest(
            query_id="q-1",
            question="What?",
            answer_status="success",
            is_useful=False,
            is_grounded=False,
            comment="Bad answer",
        )
        assert req.comment == "Bad answer"

    def test_missing_required_raises(self):
        """Missing required fields raises ValidationError."""
        with pytest.raises(ValidationError):
            FeedbackRequest(query_id="q-1")


class TestFeedbackResponse:
    """Tests for FeedbackResponse Pydantic model."""

    def test_success(self):
        """Successful feedback response."""
        resp = FeedbackResponse(is_success=True, message="OK")
        assert resp.is_success is True
        assert resp.message == "OK"

    def test_failure(self):
        """Failed feedback response."""
        resp = FeedbackResponse(is_success=False, message="Failed")
        assert resp.is_success is False


class TestRawLLMCitation:
    """Tests for RawLLMCitation Pydantic model."""

    def test_basic(self):
        """Basic construction."""
        cit = RawLLMCitation(chunk_id="c1", citation_label="label")
        assert cit.chunk_id == "c1"
        assert cit.citation_label == "label"

    def test_missing_field_raises(self):
        """Both fields are required."""
        with pytest.raises(ValidationError):
            RawLLMCitation(chunk_id="c1")


class TestParsedLLMResponse:
    """Tests for ParsedLLMResponse Pydantic model."""

    def test_nested_citations(self):
        """Citations list contains RawLLMCitation objects."""
        resp = ParsedLLMResponse(
            status="success",
            answer_markdown="Text.",
            citations=[
                RawLLMCitation(chunk_id="c1", citation_label="l1"),
                RawLLMCitation(chunk_id="c2", citation_label="l2"),
            ],
            limitations=["lim"],
            reasoning_summary="reason",
        )
        assert len(resp.citations) == 2
        assert resp.citations[0].chunk_id == "c1"
        assert resp.citations[1].citation_label == "l2"

    def test_empty_citations(self):
        """Empty citations list is valid."""
        resp = ParsedLLMResponse(
            status="success",
            answer_markdown="Text.",
            citations=[],
            limitations=[],
            reasoning_summary="reason",
        )
        assert resp.citations == []

    def test_from_dict(self):
        """Can be constructed from a raw dictionary (as from json.loads)."""
        raw_response = {
            "status": "success",
            "answer_markdown": "A.",
            "citations": [{"chunk_id": "c1", "citation_label": "l1"}],
            "limitations": [],
            "reasoning_summary": "R.",
        }
        resp = ParsedLLMResponse(**raw_response)
        assert resp.citations[0].chunk_id == "c1"
