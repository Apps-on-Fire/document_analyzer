"""Tests for nextlex_shared.schemas — Pydantic models."""

import pytest

from nextlex_shared.schemas import (
    AnswerResponse,
    ChunkMetadata,
    EvidenceChunk,
    FeedbackRequest,
    QueryRequest,
)


def _make_chunk_metadata(**overrides):
    """Return valid ChunkMetadata kwargs merged with *overrides*."""
    defaults = {
        "document_id": "cfr/2025/title-1/part-1",
        "source_filename": "sample.pdf",
        "title_year": 2025,
        "title_number": 1,
        "part": "1",
        "page_start": 1,
        "page_end": 3,
        "parent_section_id": "cfr/2025/title-1/part-1/section-1.1",
        "chunk_id": "cfr/2025/title-1/part-1/section-1.1#chunk-0000",
        "citation_label": "1 CFR § 1.1, page 1, sample.pdf",
        "embedding_model": "text-embedding-3-small",
        "parser_version": "0.1.0",
    }
    defaults.update(overrides)
    return defaults


# ── ChunkMetadata ────────────────────────────────────────────────────────────


class TestChunkMetadata:
    """Tests for ChunkMetadata model."""

    def test_required_fields(self):
        """All required fields are accepted and stored."""
        chunk_kwargs = _make_chunk_metadata()
        cm = ChunkMetadata(**chunk_kwargs)
        assert cm.document_id == chunk_kwargs["document_id"]
        assert cm.title_year == 2025
        assert cm.page_start == 1
        assert cm.page_end == 3

    def test_optional_fields_default_none(self):
        """Optional fields default to None."""
        cm = ChunkMetadata(**_make_chunk_metadata())
        assert cm.subpart is None
        assert cm.section is None
        assert cm.appendix is None

    def test_optional_fields_set(self):
        """Optional fields can be explicitly set."""
        cm = ChunkMetadata(
            **_make_chunk_metadata(subpart="A", section="1.1", appendix="B"),
        )
        assert cm.subpart == "A"
        assert cm.section == "1.1"
        assert cm.appendix == "B"

    def test_missing_required_field_raises(self):
        """Omitting a required field raises a validation error."""
        incomplete_kwargs = _make_chunk_metadata()
        del incomplete_kwargs["chunk_id"]
        with pytest.raises(Exception):
            ChunkMetadata(**incomplete_kwargs)

    def test_serialization_roundtrip(self):
        """model_dump / model_validate produce equivalent objects."""
        original = ChunkMetadata(**_make_chunk_metadata(section="1.1"))
        dumped = original.model_dump()
        restored = ChunkMetadata.model_validate(dumped)
        assert restored == original


# ── EvidenceChunk ────────────────────────────────────────────────────────────


class TestEvidenceChunk:
    """Tests for EvidenceChunk model."""

    def _make_evidence_chunk(self, **overrides):
        """Build valid EvidenceChunk kwargs."""
        defaults = {
            "chunk_id": "cfr/2025/title-1/part-1/section-1.1#chunk-0000",
            "citation_label": "1 CFR § 1.1, page 1, sample.pdf",
            "text": "Some regulation text.",
            "parent_section_id": "cfr/2025/title-1/part-1/section-1.1",
            "score": 0.95,
            "metadata": ChunkMetadata(**_make_chunk_metadata()),
        }
        defaults.update(overrides)
        return defaults

    def test_construction(self):
        """EvidenceChunk can be built with nested ChunkMetadata."""
        ec = EvidenceChunk(**self._make_evidence_chunk())
        assert ec.score == 0.95
        assert isinstance(ec.metadata, ChunkMetadata)

    def test_nested_metadata_accessible(self):
        """Nested metadata fields are accessible."""
        ec = EvidenceChunk(**self._make_evidence_chunk())
        assert ec.metadata.document_id == "cfr/2025/title-1/part-1"

    def test_serialization_roundtrip(self):
        """Serialization preserves nested structure."""
        original = EvidenceChunk(**self._make_evidence_chunk())
        dumped = original.model_dump()
        restored = EvidenceChunk.model_validate(dumped)
        assert restored == original


# ── QueryRequest ─────────────────────────────────────────────────────────────


class TestQueryRequest:
    """Tests for QueryRequest model."""

    def test_defaults(self):
        """top_k defaults to 10; filters default to None."""
        qr = QueryRequest(question="What is CFR?")
        assert qr.question == "What is CFR?"
        assert qr.top_k == 10
        assert qr.title_filter is None
        assert qr.part_filter is None

    def test_custom_values(self):
        """All fields can be explicitly set."""
        qr = QueryRequest(
            question="Test?",
            title_filter=42,
            part_filter="100",
            top_k=5,
        )
        assert qr.title_filter == 42
        assert qr.part_filter == "100"
        assert qr.top_k == 5

    def test_missing_question_raises(self):
        """Omitting the required question field raises."""
        with pytest.raises(Exception):
            QueryRequest()


# ── AnswerResponse ───────────────────────────────────────────────────────────


class TestAnswerResponse:
    """Tests for AnswerResponse model."""

    def _make_answer_response(self, **overrides):
        """Build valid AnswerResponse kwargs."""
        defaults = {
            "status": "success",
            "answer_markdown": "The answer is **yes**.",
            "citations": [{"label": "1 CFR § 1.1"}],
            "limitations": ["Only 2025 data considered."],
            "reasoning_summary": "Found in title 1.",
            "query_id": "q-001",
            "evidence_chunks": [],
        }
        defaults.update(overrides)
        return defaults

    def test_full_construction(self):
        """All fields are stored correctly."""
        ar = AnswerResponse(**self._make_answer_response())
        assert ar.status == "success"
        assert ar.answer_markdown == "The answer is **yes**."
        assert len(ar.citations) == 1
        assert ar.limitations == ["Only 2025 data considered."]
        assert ar.query_id == "q-001"
        assert ar.evidence_chunks == []

    def test_with_evidence_chunks(self):
        """evidence_chunks accepts EvidenceChunk instances."""
        ec = EvidenceChunk(
            chunk_id="c1",
            citation_label="lbl",
            text="txt",
            parent_section_id="s1",
            score=0.8,
            metadata=ChunkMetadata(**_make_chunk_metadata()),
        )
        ar = AnswerResponse(**self._make_answer_response(evidence_chunks=[ec]))
        assert len(ar.evidence_chunks) == 1
        assert ar.evidence_chunks[0].score == 0.8


# ── FeedbackRequest ──────────────────────────────────────────────────────────


class TestFeedbackRequest:
    """Tests for FeedbackRequest model."""

    def test_required_fields(self):
        """All required fields are accepted."""
        fr = FeedbackRequest(
            query_id="q-001",
            question="What is CFR?",
            answer_status="success",
            is_useful=True,
            is_grounded=True,
        )
        assert fr.query_id == "q-001"
        assert fr.is_useful is True
        assert fr.is_grounded is True

    def test_default_comment(self):
        """comment defaults to empty string."""
        fr = FeedbackRequest(
            query_id="q-001",
            question="What is CFR?",
            answer_status="success",
            is_useful=False,
            is_grounded=False,
        )
        assert fr.comment == ""

    def test_custom_comment(self):
        """comment can be set explicitly."""
        fr = FeedbackRequest(
            query_id="q-001",
            question="Q",
            answer_status="success",
            is_useful=True,
            is_grounded=True,
            comment="Great answer!",
        )
        assert fr.comment == "Great answer!"

    def test_missing_required_raises(self):
        """Omitting a required field raises."""
        with pytest.raises(Exception):
            FeedbackRequest(query_id="q-001")
