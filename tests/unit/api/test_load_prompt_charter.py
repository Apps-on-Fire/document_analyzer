"""Tests for the load_prompt_charter service."""

from unittest.mock import MagicMock

import pytest

from src.application.services.load_prompt_charter import (
    build_system_prompt,
    format_evidence_block,
    load_charter,
)
from src.domain.models.evidence import EvidenceChunk


def _chunk(chunk_id: str, citation_label: str, text: str) -> EvidenceChunk:
    """Create a minimal EvidenceChunk for prompt formatting tests."""
    return EvidenceChunk(
        chunk_id=chunk_id,
        citation_label=citation_label,
        text=text,
        parent_section_id="sec-1",
        score=0.9,
        metadata={},
    )


class TestLoadCharter:
    """Tests for charter delegation to the prompt store."""

    def test_delegates_to_store(self, mock_prompt_store):
        """load_charter calls prompt_store.load_charter with the version."""
        result = load_charter(mock_prompt_store, "legal_qa_v1")

        mock_prompt_store.load_charter.assert_called_once_with("legal_qa_v1")
        assert "system_prompt_template" in result

    def test_returns_store_value(self):
        """Return value is whatever the store returns."""
        store = MagicMock()
        expected_charter = {"system_prompt_template": "tmpl", "extra": "val"}
        store.load_charter.return_value = expected_charter

        result = load_charter(store, "v2")

        assert result == expected_charter


class TestFormatEvidenceBlock:
    """Tests for evidence block formatting."""

    def test_empty_evidence(self):
        """Empty evidence list returns placeholder text."""
        result = format_evidence_block([])
        assert result == "(No evidence available)"

    def test_single_chunk(self):
        """Single chunk produces one EVIDENCE[1] block."""
        evidence = [_chunk("c1", "14 CFR 25.205", "Wing load text.")]
        result = format_evidence_block(evidence)

        assert "EVIDENCE[1]" in result
        assert "14 CFR 25.205" in result
        assert "c1" in result
        assert "Wing load text." in result
        assert "EVIDENCE[2]" not in result

    def test_multiple_chunks(self):
        """Multiple chunks are numbered sequentially."""
        evidence = [
            _chunk("c1", "label-1", "text-1"),
            _chunk("c2", "label-2", "text-2"),
            _chunk("c3", "label-3", "text-3"),
        ]
        result = format_evidence_block(evidence)

        assert "EVIDENCE[1]" in result
        assert "EVIDENCE[2]" in result
        assert "EVIDENCE[3]" in result
        assert "label-1" in result
        assert "label-3" in result


class TestBuildSystemPrompt:
    """Tests for system prompt assembly."""

    def test_template_interpolation(self):
        """Evidence block is injected into the charter template."""
        charter = {
            "system_prompt_template": "Instructions:\n{evidence_block}\nEnd.",
        }
        evidence = [_chunk("c1", "label-1", "text-1")]

        result = build_system_prompt(charter, evidence)

        assert result.startswith("Instructions:")
        assert "EVIDENCE[1]" in result
        assert result.endswith("End.")

    def test_with_empty_evidence(self):
        """Empty evidence injects the placeholder."""
        charter = {
            "system_prompt_template": "Context: {evidence_block}",
        }
        result = build_system_prompt(charter, [])

        assert "(No evidence available)" in result

    def test_missing_template_key_raises(self):
        """Missing system_prompt_template key raises KeyError."""
        charter = {"other_key": "value"}
        with pytest.raises(KeyError):
            build_system_prompt(charter, [])
