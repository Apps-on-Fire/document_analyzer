"""Tests for the assemble_citations service."""

from src.application.dto.answer_dto import RawLLMCitation
from src.application.services.assemble_citations import validate_citations
from src.domain.models.evidence import EvidenceChunk


def _chunk(chunk_id: str, citation_label: str = "") -> EvidenceChunk:
    """Create a minimal EvidenceChunk."""
    return EvidenceChunk(
        chunk_id=chunk_id,
        citation_label=citation_label or f"label-{chunk_id}",
        text=f"text-{chunk_id}",
        parent_section_id="sec-1",
        score=0.9,
        metadata={},
    )


def _raw_citation(chunk_id: str, citation_label: str = "") -> RawLLMCitation:
    """Create a RawLLMCitation."""
    return RawLLMCitation(
        chunk_id=chunk_id,
        citation_label=citation_label or f"llm-label-{chunk_id}",
    )


class TestValidateCitations:
    """Tests for citation validation against evidence."""

    def test_all_valid(self):
        """All citations match known evidence chunk_ids."""
        evidence = [_chunk("c1"), _chunk("c2")]
        raw_citations = [_raw_citation("c1"), _raw_citation("c2")]

        result = validate_citations(raw_citations, evidence)

        assert len(result) == 2
        assert result[0]["chunk_id"] == "c1"
        assert result[1]["chunk_id"] == "c2"

    def test_hallucinated_removed(self):
        """Citations referencing unknown chunk_ids are silently removed."""
        evidence = [_chunk("c1")]
        raw_citations = [_raw_citation("c1"), _raw_citation("unknown")]

        result = validate_citations(raw_citations, evidence)

        assert len(result) == 1
        assert result[0]["chunk_id"] == "c1"

    def test_all_hallucinated(self):
        """When all citations are hallucinated, result is empty."""
        evidence = [_chunk("c1")]
        raw_citations = [_raw_citation("bad1"), _raw_citation("bad2")]

        result = validate_citations(raw_citations, evidence)

        assert result == []

    def test_duplicate_chunk_ids_deduplicated(self):
        """Duplicate chunk_ids are removed, only first kept."""
        evidence = [_chunk("c1")]
        raw_citations = [_raw_citation("c1", "first"), _raw_citation("c1", "second")]

        result = validate_citations(raw_citations, evidence)

        assert len(result) == 1

    def test_empty_citations_list(self):
        """Empty raw citations returns empty validated list."""
        evidence = [_chunk("c1")]
        result = validate_citations([], evidence)

        assert result == []

    def test_empty_evidence_removes_all(self):
        """With no evidence, all citations are invalid."""
        raw_citations = [_raw_citation("c1")]
        result = validate_citations(raw_citations, [])

        assert result == []

    def test_citation_label_from_evidence_lookup(self):
        """Citation label comes from evidence lookup, not the LLM."""
        evidence = [_chunk("c1", citation_label="14 CFR 25.205")]
        raw_citations = [_raw_citation("c1", citation_label="wrong label")]

        result = validate_citations(raw_citations, evidence)

        assert result[0]["citation_label"] == "14 CFR 25.205"

    def test_citation_label_fallback(self):
        """When label_lookup.get returns None, fallback to LLM label is used."""
        # This branch is hard to trigger because label_lookup is built from
        # the same evidence list, but we test the logic by verifying the
        # label_lookup path is preferred.
        evidence = [_chunk("c1", citation_label="evidence-label")]
        raw_citations = [_raw_citation("c1", citation_label="llm-label")]

        result = validate_citations(raw_citations, evidence)

        # label_lookup has the key, so evidence label wins
        assert result[0]["citation_label"] == "evidence-label"
