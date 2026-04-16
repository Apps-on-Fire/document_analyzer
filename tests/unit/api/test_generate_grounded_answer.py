"""Tests for the generate_grounded_answer service."""

import json
from unittest.mock import MagicMock

import pytest

from src.application.services.generate_grounded_answer import (
    _build_error_answer,
    _build_insufficient_evidence_answer,
    _has_sufficient_evidence,
    _parse_llm_response,
    generate,
)
from src.domain.models.evidence import EvidenceChunk


def _chunk(chunk_id: str, score: float) -> EvidenceChunk:
    """Create a minimal EvidenceChunk."""
    return EvidenceChunk(
        chunk_id=chunk_id,
        citation_label=f"label-{chunk_id}",
        text=f"text-{chunk_id}",
        parent_section_id="sec-1",
        score=score,
        metadata={},
    )


# ---- _has_sufficient_evidence ----------------------------------------------


class TestHasSufficientEvidence:
    """Tests for evidence sufficiency check."""

    def test_all_below_threshold(self):
        """All scores below 0.005 returns False."""
        evidence = [_chunk("a", 0.001), _chunk("b", 0.003)]
        assert _has_sufficient_evidence(evidence) is False

    def test_one_above_threshold(self):
        """At least one score above 0.005 returns True."""
        evidence = [_chunk("a", 0.001), _chunk("b", 0.01)]
        assert _has_sufficient_evidence(evidence) is True

    def test_exactly_at_threshold(self):
        """Score equal to threshold (0.005) returns False (strict >)."""
        evidence = [_chunk("a", 0.005)]
        assert _has_sufficient_evidence(evidence) is False

    def test_empty_list(self):
        """Empty evidence list returns False."""
        assert _has_sufficient_evidence([]) is False


# ---- _build_insufficient_evidence_answer -----------------------------------


class TestBuildInsufficientEvidenceAnswer:
    """Tests for insufficient-evidence answer construction."""

    def test_correct_status_and_fields(self, sample_query, sample_evidence):
        """Answer has status=insufficient_evidence and expected fields."""
        answer = _build_insufficient_evidence_answer(sample_query, sample_evidence)

        assert answer.status == "insufficient_evidence"
        assert "does not contain sufficient" in answer.answer_markdown
        assert answer.citations == []
        assert len(answer.limitations) == 1
        assert answer.query_id == sample_query.query_id
        assert answer.evidence_used == sample_evidence


# ---- _parse_llm_response --------------------------------------------------


class TestParseLLMResponse:
    """Tests for LLM response JSON parsing."""

    def test_valid_json(self):
        """Valid JSON string is parsed into ParsedLLMResponse."""
        raw_text = json.dumps(
            {
                "status": "success",
                "answer_markdown": "Answer.",
                "citations": [{"chunk_id": "c1", "citation_label": "l1"}],
                "limitations": [],
                "reasoning_summary": "Reasoning.",
            }
        )
        parsed = _parse_llm_response(raw_text)
        assert parsed.status == "success"
        assert parsed.citations[0].chunk_id == "c1"

    def test_invalid_json_raises(self):
        """Non-JSON string raises ValueError (from json.JSONDecodeError)."""
        with pytest.raises((json.JSONDecodeError, ValueError)):
            _parse_llm_response("not json at all")

    def test_missing_field_raises(self):
        """JSON missing required fields raises an error."""
        raw_text = json.dumps({"status": "success"})
        with pytest.raises((ValueError, KeyError)):
            _parse_llm_response(raw_text)


# ---- _build_error_answer ---------------------------------------------------


class TestBuildErrorAnswer:
    """Tests for error answer construction."""

    def test_correct_status_and_error_message(self, sample_query, sample_evidence):
        """Error answer includes the error message in limitations."""
        answer = _build_error_answer(sample_query, sample_evidence, "test error")

        assert answer.status == "insufficient_evidence"
        assert "error occurred" in answer.answer_markdown
        assert "test error" in answer.limitations[0]
        assert answer.query_id == sample_query.query_id


# ---- generate (full orchestration) -----------------------------------------


class TestGenerate:
    """Tests for the top-level generate function."""

    def test_empty_evidence_returns_insufficient(
        self, sample_query, mock_llm, mock_prompt_store
    ):
        """Empty evidence list returns insufficient_evidence without calling LLM."""
        answer = generate(sample_query, [], mock_llm, mock_prompt_store)

        assert answer.status == "insufficient_evidence"
        mock_llm.generate.assert_not_called()

    def test_low_scores_returns_insufficient(
        self, sample_query, mock_llm, mock_prompt_store
    ):
        """All evidence below threshold returns insufficient_evidence."""
        low_evidence = [_chunk("a", 0.001), _chunk("b", 0.003)]
        answer = generate(sample_query, low_evidence, mock_llm, mock_prompt_store)

        assert answer.status == "insufficient_evidence"
        mock_llm.generate.assert_not_called()

    def test_success_path(self, sample_query, mock_llm, mock_prompt_store):
        """Valid evidence + valid LLM response yields success answer."""
        evidence = [_chunk("chunk-1", 0.9)]
        mock_llm.generate.return_value = json.dumps(
            {
                "status": "success",
                "answer_markdown": "The answer.",
                "citations": [
                    {"chunk_id": "chunk-1", "citation_label": "label-chunk-1"}
                ],
                "limitations": [],
                "reasoning_summary": "Reasoning.",
            }
        )

        answer = generate(sample_query, evidence, mock_llm, mock_prompt_store)

        assert answer.status == "success"
        assert answer.answer_markdown == "The answer."
        assert len(answer.citations) == 1
        assert answer.query_id == sample_query.query_id
        mock_llm.generate.assert_called_once()

    def test_llm_exception_returns_error(self, sample_query, mock_prompt_store):
        """LLM raising an exception returns an error answer."""
        failing_llm = MagicMock()
        failing_llm.generate.side_effect = RuntimeError("API down")

        evidence = [_chunk("a", 0.9)]
        answer = generate(sample_query, evidence, failing_llm, mock_prompt_store)

        assert answer.status == "insufficient_evidence"
        assert "error" in answer.answer_markdown.lower()
        assert "API down" in answer.limitations[0]

    def test_llm_invalid_json_returns_error(self, sample_query, mock_prompt_store):
        """LLM returning invalid JSON returns an error answer."""
        bad_llm = MagicMock()
        bad_llm.generate.return_value = "not valid json {{"

        evidence = [_chunk("a", 0.9)]
        answer = generate(sample_query, evidence, bad_llm, mock_prompt_store)

        assert answer.status == "insufficient_evidence"
        assert "error" in answer.answer_markdown.lower()

    def test_llm_incomplete_json_returns_error(self, sample_query, mock_prompt_store):
        """LLM returning JSON missing required fields returns error answer."""
        partial_llm = MagicMock()
        partial_llm.generate.return_value = json.dumps({"status": "success"})

        evidence = [_chunk("a", 0.9)]
        answer = generate(sample_query, evidence, partial_llm, mock_prompt_store)

        assert answer.status == "insufficient_evidence"
