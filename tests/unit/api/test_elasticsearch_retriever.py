"""Tests for the Elasticsearch retriever infrastructure adapter."""

from unittest.mock import MagicMock, patch

import pytest

from src.domain.models.query import LegalQuery
from src.infrastructure.search.elasticsearch_retriever import (
    ElasticsearchRetriever,
    _build_metadata_filters,
    _hit_to_evidence,
)


def _make_hit(
    chunk_id: str = "c1",
    citation_label: str = "label",
    text: str = "body",
    hit_score: float = 1.5,
) -> dict:
    """Build a fake Elasticsearch hit dictionary."""
    return {
        "_id": f"es-{chunk_id}",
        "_score": hit_score,
        "_source": {
            "chunk_id": chunk_id,
            "citation_label": citation_label,
            "text": text,
            "parent_section_id": "sec-1",
            "metadata": {"title": 14},
        },
    }


def _make_es_response(hits: list[dict]) -> dict:
    """Wrap hits in an Elasticsearch response envelope."""
    return {"hits": {"hits": hits}}


# ---- _build_metadata_filters -----------------------------------------------


class TestBuildMetadataFilters:
    """Tests for Elasticsearch filter clause construction."""

    def test_no_filters(self):
        """No filters set returns empty list."""
        query = LegalQuery(question="q", query_id="1")
        assert _build_metadata_filters(query) == []

    def test_title_only(self):
        """Title filter generates a single term clause."""
        query = LegalQuery(question="q", query_id="1", title_filter=14)
        filters = _build_metadata_filters(query)

        assert len(filters) == 1
        assert filters[0] == {"term": {"title_number": 14}}

    def test_part_only(self):
        """Part filter generates a single term clause."""
        query = LegalQuery(question="q", query_id="1", part_filter="25")
        filters = _build_metadata_filters(query)

        assert len(filters) == 1
        assert filters[0] == {"term": {"part": "25"}}

    def test_both_filters(self):
        """Both filters generate two term clauses."""
        query = LegalQuery(
            question="q", query_id="1", title_filter=14, part_filter="25"
        )
        filters = _build_metadata_filters(query)

        assert len(filters) == 2


# ---- _hit_to_evidence ------------------------------------------------------


class TestHitToEvidence:
    """Tests for Elasticsearch hit to EvidenceChunk conversion."""

    def test_correct_field_mapping(self):
        """All fields are mapped from the hit source."""
        hit = _make_hit(chunk_id="c1", citation_label="lbl", text="body", hit_score=2.0)
        chunk = _hit_to_evidence(hit)

        assert chunk.chunk_id == "c1"
        assert chunk.citation_label == "lbl"
        assert chunk.text == "body"
        assert chunk.parent_section_id == "sec-1"
        assert chunk.score == 2.0
        assert "chunk_id" in chunk.metadata
        assert "citation_label" in chunk.metadata

    def test_missing_chunk_id_falls_back_to_es_id(self):
        """When chunk_id is absent in source, _id is used as fallback."""
        hit = {
            "_id": "es-fallback-id",
            "_score": 1.0,
            "_source": {
                "text": "text",
            },
        }
        chunk = _hit_to_evidence(hit)

        assert chunk.chunk_id == "es-fallback-id"

    def test_missing_score_defaults_to_zero(self):
        """When _score is absent, score defaults to 0.0."""
        hit = {
            "_id": "id",
            "_source": {"chunk_id": "c1"},
        }
        chunk = _hit_to_evidence(hit)

        assert chunk.score == 0.0


# ---- ElasticsearchRetriever methods ----------------------------------------


class TestElasticsearchRetrieverBM25:
    """Tests for BM25 search method."""

    @patch("src.infrastructure.search.elasticsearch_retriever.openai.OpenAI")
    def test_bm25_search_query_construction(self, mock_openai_class):
        """bm25_search builds a bool query with must + filter."""
        mock_es = MagicMock()
        mock_es.search.return_value = _make_es_response([_make_hit()])
        mock_openai_class.return_value = MagicMock()

        retriever = ElasticsearchRetriever(
            es_client=mock_es,
            openai_api_key="key",
        )
        filters = [{"term": {"metadata.title_number": 14}}]
        results = retriever.bm25_search("wing load", filters, size=10)

        call_kwargs = mock_es.search.call_args
        search_body = call_kwargs.kwargs.get("body", call_kwargs[1].get("body"))
        assert search_body["query"]["bool"]["must"][0] == {
            "match": {"text": "wing load"}
        }
        assert search_body["query"]["bool"]["filter"] == filters
        assert search_body["size"] == 10
        assert len(results) == 1


class TestElasticsearchRetrieverVector:
    """Tests for vector search method."""

    @patch("src.infrastructure.search.elasticsearch_retriever.openai.OpenAI")
    def test_vector_search_knn_construction(self, mock_openai_class):
        """vector_search builds a kNN query body."""
        mock_es = MagicMock()
        mock_es.search.return_value = _make_es_response([_make_hit()])
        mock_openai_class.return_value = MagicMock()

        retriever = ElasticsearchRetriever(
            es_client=mock_es,
            openai_api_key="key",
        )
        embedding = [0.1, 0.2, 0.3]
        results = retriever.vector_search(embedding, filters=[], size=5)

        call_kwargs = mock_es.search.call_args
        search_body = call_kwargs.kwargs.get("body", call_kwargs[1].get("body"))
        assert search_body["knn"]["field"] == "embedding"
        assert search_body["knn"]["query_vector"] == embedding
        assert search_body["knn"]["k"] == 5
        assert "filter" not in search_body["knn"]  # empty filters removed
        assert len(results) == 1

    @patch("src.infrastructure.search.elasticsearch_retriever.openai.OpenAI")
    def test_vector_search_with_filters(self, mock_openai_class):
        """vector_search includes filter when filters are non-empty."""
        mock_es = MagicMock()
        mock_es.search.return_value = _make_es_response([])
        mock_openai_class.return_value = MagicMock()

        retriever = ElasticsearchRetriever(
            es_client=mock_es,
            openai_api_key="key",
        )
        filters = [{"term": {"metadata.part": "25"}}]
        retriever.vector_search([0.1], filters=filters, size=5)

        call_kwargs = mock_es.search.call_args
        search_body = call_kwargs.kwargs.get("body", call_kwargs[1].get("body"))
        assert "filter" in search_body["knn"]


class TestElasticsearchRetrieverCitationLookup:
    """Tests for citation lookup method."""

    @patch("src.infrastructure.search.elasticsearch_retriever.openai.OpenAI")
    def test_citation_lookup_phrase_matching(self, mock_openai_class):
        """citation_lookup uses match_phrase on citation_label."""
        mock_es = MagicMock()
        mock_es.search.return_value = _make_es_response([_make_hit()])
        mock_openai_class.return_value = MagicMock()

        retriever = ElasticsearchRetriever(
            es_client=mock_es,
            openai_api_key="key",
        )
        results = retriever.citation_lookup("25.205")

        call_kwargs = mock_es.search.call_args
        search_body = call_kwargs.kwargs.get("body", call_kwargs[1].get("body"))
        assert search_body["query"]["match_phrase"]["citation_label"] == "25.205"
        assert search_body["size"] == 5
        assert len(results) == 1


class TestElasticsearchRetrieverRetrieve:
    """Tests for the main retrieve orchestration method."""

    @patch("src.infrastructure.search.elasticsearch_retriever.openai.OpenAI")
    def test_retrieve_combines_bm25_and_vector(self, mock_openai_class):
        """retrieve runs BM25 + vector search and combines results."""
        mock_es = MagicMock()
        bm25_hit = _make_hit(chunk_id="bm25-1", hit_score=2.0)
        vector_hit = _make_hit(chunk_id="vec-1", hit_score=0.95)

        mock_es.search.side_effect = [
            _make_es_response([bm25_hit]),
            _make_es_response([vector_hit]),
        ]

        mock_openai_instance = MagicMock()
        mock_openai_instance.embeddings.create.return_value = MagicMock(
            data=[MagicMock(embedding=[0.1, 0.2])]
        )
        mock_openai_class.return_value = mock_openai_instance

        retriever = ElasticsearchRetriever(
            es_client=mock_es,
            openai_api_key="key",
        )
        query = LegalQuery(question="wing load", query_id="q-1", top_k=10)
        results = retriever.retrieve(query)

        assert len(results) == 2
        chunk_ids = {chunk.chunk_id for chunk in results}
        assert "bm25-1" in chunk_ids
        assert "vec-1" in chunk_ids
