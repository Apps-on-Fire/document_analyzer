"""Tests for the retrieve_authority service (hybrid retrieval orchestration)."""

import pytest

from src.application.services.retrieve_authority import (
    _collect_rankings,
    _contains_section_reference,
    _deduplicate,
    _fuse_and_trim,
    reciprocal_rank_fusion,
    retrieve,
)
from src.domain.models.evidence import EvidenceChunk
from src.domain.models.query import LegalQuery


def _chunk(chunk_id: str, score: float = 0.5) -> EvidenceChunk:
    """Create a minimal EvidenceChunk for testing."""
    return EvidenceChunk(
        chunk_id=chunk_id,
        citation_label=f"label-{chunk_id}",
        text=f"text-{chunk_id}",
        parent_section_id="sec-1",
        score=score,
        metadata={},
    )


# ---- reciprocal_rank_fusion ------------------------------------------------


class TestReciprocalRankFusion:
    """Tests for the RRF merging function."""

    def test_single_ranking(self):
        """Single ranking preserves order; scores follow 1/(k+rank)."""
        ranking = [_chunk("a", 0.9), _chunk("b", 0.8)]
        merged = reciprocal_rank_fusion([ranking], k=60)

        assert [c.chunk_id for c in merged] == ["a", "b"]
        assert merged[0].score == pytest.approx(1.0 / 61)
        assert merged[1].score == pytest.approx(1.0 / 62)

    def test_multiple_rankings(self):
        """Items appearing in multiple rankings accumulate RRF scores."""
        ranking_1 = [_chunk("a", 0.9), _chunk("b", 0.8)]
        ranking_2 = [_chunk("b", 0.7), _chunk("c", 0.6)]
        merged = reciprocal_rank_fusion([ranking_1, ranking_2], k=60)

        expected_score_a = 1.0 / 61
        expected_score_b = 1.0 / 62 + 1.0 / 61
        expected_score_c = 1.0 / 62

        assert merged[0].chunk_id == "b"
        assert merged[0].score == pytest.approx(expected_score_b)
        assert merged[1].chunk_id == "a"
        assert merged[1].score == pytest.approx(expected_score_a)
        assert merged[2].chunk_id == "c"
        assert merged[2].score == pytest.approx(expected_score_c)

    def test_empty_rankings(self):
        """Empty input returns empty output."""
        assert reciprocal_rank_fusion([]) == []

    def test_empty_inner_lists(self):
        """Empty inner rankings are harmless."""
        assert reciprocal_rank_fusion([[], []]) == []

    def test_deduplication_keeps_highest_score(self):
        """When the same chunk_id appears in multiple rankings, keep the one with higher original score."""
        ranking_1 = [_chunk("a", 0.3)]
        ranking_2 = [_chunk("a", 0.9)]
        merged = reciprocal_rank_fusion([ranking_1, ranking_2], k=60)

        assert len(merged) == 1
        assert merged[0].chunk_id == "a"
        # The text should come from the higher-scored chunk in chunk_map
        # RRF score should be sum of both appearances
        assert merged[0].score == pytest.approx(1.0 / 61 + 1.0 / 61)


# ---- _contains_section_reference -------------------------------------------


class TestContainsSectionReference:
    """Tests for section reference detection."""

    @pytest.mark.parametrize(
        "question, expected",
        [
            ("What does § 25.205 say?", "§ 25.205"),
            ("Under § 1.1(a) the rule states", "§ 1.1(a)"),
            ("See § 91.103(b)(2) for details", "§ 91.103(b)(2)"),
        ],
    )
    def test_found(self, question: str, expected: str):
        """Section references are detected."""
        assert _contains_section_reference(question) == expected

    @pytest.mark.parametrize(
        "question",
        [
            "What is the wing-load requirement?",
            "No section ref here",
            "Section 25 without the symbol",
        ],
    )
    def test_not_found(self, question: str):
        """Non-matching text returns None."""
        assert _contains_section_reference(question) is None


# ---- _deduplicate ----------------------------------------------------------


class TestDeduplicate:
    """Tests for chunk deduplication."""

    def test_removes_duplicates(self):
        """Duplicate chunk_ids are removed, first occurrence kept."""
        chunks = [_chunk("a", 0.9), _chunk("b", 0.7), _chunk("a", 0.3)]
        result = _deduplicate(chunks)
        assert [c.chunk_id for c in result] == ["a", "b"]
        assert result[0].score == 0.9

    def test_no_duplicates(self):
        """All unique chunks are preserved."""
        chunks = [_chunk("a"), _chunk("b"), _chunk("c")]
        assert len(_deduplicate(chunks)) == 3

    def test_empty_list(self):
        """Empty input returns empty output."""
        assert _deduplicate([]) == []


# ---- _collect_rankings -----------------------------------------------------


class TestCollectRankings:
    """Tests for ranking collection across retrieval strategies."""

    def test_with_section_reference(self, mock_retriever):
        """Section reference triggers an extra citation lookup call."""
        query = LegalQuery(
            question="What does § 25.205 say?",
            query_id="q-1",
        )
        rankings = _collect_rankings(query, mock_retriever)

        # Should have two calls: citation lookup + full retrieval
        assert mock_retriever.retrieve.call_count == 2
        assert len(rankings) == 2

    def test_without_section_reference(self, mock_retriever):
        """No section reference means only one retrieval call."""
        query = LegalQuery(
            question="What is the wing-load requirement?",
            query_id="q-1",
        )
        rankings = _collect_rankings(query, mock_retriever)

        assert mock_retriever.retrieve.call_count == 1
        assert len(rankings) == 1

    def test_citation_lookup_returns_empty(self, mock_retriever):
        """Empty citation lookup result is not appended."""
        mock_retriever.retrieve.side_effect = [
            [],  # citation lookup returns nothing
            [_chunk("a")],  # full retrieval
        ]
        query = LegalQuery(question="Under § 25.205", query_id="q-1")
        rankings = _collect_rankings(query, mock_retriever)

        assert len(rankings) == 1

    def test_all_retrievals_empty(self, mock_retriever):
        """When everything returns empty, rankings list is empty."""
        mock_retriever.retrieve.return_value = []
        query = LegalQuery(question="Nothing here", query_id="q-1")
        rankings = _collect_rankings(query, mock_retriever)

        assert rankings == []


# ---- _fuse_and_trim --------------------------------------------------------


class TestFuseAndTrim:
    """Tests for fusing and trimming results."""

    def test_trims_to_top_k(self):
        """Output is capped at top_k."""
        rankings = [[_chunk(f"c-{i}") for i in range(20)]]
        result = _fuse_and_trim(rankings, top_k=5, query_id="q-1")
        assert len(result) == 5

    def test_preserves_order(self):
        """Results maintain RRF score ordering after trimming."""
        ranking = [_chunk("a", 0.9), _chunk("b", 0.5)]
        result = _fuse_and_trim([ranking], top_k=10, query_id="q-1")
        assert result[0].chunk_id == "a"


# ---- retrieve (full orchestration) -----------------------------------------


class TestRetrieve:
    """Tests for the top-level retrieve function."""

    def test_full_orchestration(self, mock_retriever):
        """Happy path: retrieves, fuses, deduplicates, and trims."""
        query = LegalQuery(question="What is X?", query_id="q-1", top_k=5)
        result = retrieve(query, mock_retriever)

        assert len(result) <= 5
        assert all(isinstance(chunk, EvidenceChunk) for chunk in result)

    def test_empty_results_returns_empty(self, mock_retriever):
        """When retriever returns nothing, result is []."""
        mock_retriever.retrieve.return_value = []
        query = LegalQuery(question="Nothing", query_id="q-1")
        result = retrieve(query, mock_retriever)

        assert result == []
