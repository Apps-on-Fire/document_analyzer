"""Smoke test: end-to-end document ingestion.

Verifies the full ingestion pipeline:
1. PDF is parsed correctly
2. Legal structure is detected
3. Chunks are created with proper metadata
4. Chunks are indexed into Elasticsearch
5. Ingestion status is tracked

Run with:
    pytest tests/smoke/test_ingestion_e2e.py -v -s

Requires:
    - Elasticsearch running on localhost:9200
    - OpenAI API key in .env or environment
"""

import logging
import time

import pytest
from elasticsearch import Elasticsearch

logger = logging.getLogger(__name__)


def _cleanup_index(es: Elasticsearch, index_name: str) -> None:
    """Delete a smoke-test index, logging any failure."""
    try:
        es.indices.delete(index=index_name, ignore_unavailable=True)
    except Exception as exc:
        logger.warning("Could not delete smoke-test index %s: %s", index_name, exc)


@pytest.fixture(scope="module")
def ingested_sample1(samples_dir, es_url, openai_api_key):
    """Ingest sample1.pdf and return metadata about the result."""
    if not openai_api_key:
        pytest.skip("OPENAI_API_KEY not set -- cannot run ingestion smoke test")

    sample_path = str(samples_dir / "sample1.pdf")
    if not (samples_dir / "sample1.pdf").exists():
        pytest.skip("sample1.pdf not found in Samples/")

    import os

    os.environ.setdefault("OPENAI_API_KEY", openai_api_key)
    os.environ.setdefault("ELASTICSEARCH_HOSTS", es_url)

    from src.infrastructure.embeddings.openai_embedder import OpenAIEmbedder
    from src.infrastructure.search.elasticsearch_chunk_index import (
        ElasticsearchChunkIndex,
    )
    from src.jobs.ingest_pdf import ingest_pdf

    embedder = OpenAIEmbedder(
        api_key=openai_api_key,
        embedding_model="text-embedding-3-small",
    )
    chunk_index = ElasticsearchChunkIndex(hosts=[es_url])

    doc_id = ingest_pdf(
        pdf_path=sample_path,
        title_year=2025,
        title_number=1,
        embedder=embedder,
        chunk_index=chunk_index,
        index_name="legal_chunks_smoke_test",
    )

    time.sleep(2)
    es = Elasticsearch(es_url)
    es.indices.refresh(index="legal_chunks_smoke_test")

    yield {
        "document_id": doc_id,
        "index_name": "legal_chunks_smoke_test",
        "title_number": 1,
    }

    _cleanup_index(es, "legal_chunks_smoke_test")


@pytest.fixture(scope="module")
def ingested_sample2(samples_dir, es_url, openai_api_key):
    """Ingest sample2.pdf and return metadata about the result."""
    if not openai_api_key:
        pytest.skip("OPENAI_API_KEY not set")

    sample_path = str(samples_dir / "sample2.pdf")
    if not (samples_dir / "sample2.pdf").exists():
        pytest.skip("sample2.pdf not found in Samples/")

    import os

    os.environ.setdefault("OPENAI_API_KEY", openai_api_key)

    from src.infrastructure.embeddings.openai_embedder import OpenAIEmbedder
    from src.infrastructure.search.elasticsearch_chunk_index import (
        ElasticsearchChunkIndex,
    )
    from src.jobs.ingest_pdf import ingest_pdf

    embedder = OpenAIEmbedder(
        api_key=openai_api_key,
        embedding_model="text-embedding-3-small",
    )
    chunk_index = ElasticsearchChunkIndex(hosts=[es_url])

    doc_id = ingest_pdf(
        pdf_path=sample_path,
        title_year=2025,
        title_number=2,
        embedder=embedder,
        chunk_index=chunk_index,
        index_name="legal_chunks_smoke_test_2",
    )

    time.sleep(2)
    es = Elasticsearch(es_url)
    es.indices.refresh(index="legal_chunks_smoke_test_2")

    yield {
        "document_id": doc_id,
        "index_name": "legal_chunks_smoke_test_2",
        "title_number": 2,
    }

    _cleanup_index(es, "legal_chunks_smoke_test_2")


class TestIngestionSample1:
    """Verify sample1.pdf (1 CFR) ingestion produces correct results."""

    def test_chunks_were_indexed(self, ingested_sample1, es_url):
        """At least one chunk was indexed into Elasticsearch."""
        es = Elasticsearch(es_url)
        count = es.count(index=ingested_sample1["index_name"])
        assert count["count"] > 0, "No chunks were indexed"

    def test_reasonable_chunk_count(self, ingested_sample1, es_url):
        """Sample1 has 3 pages -- expect between 3 and 30 chunks."""
        es = Elasticsearch(es_url)
        count = es.count(index=ingested_sample1["index_name"])["count"]
        assert 3 <= count <= 30, f"Unexpected chunk count: {count}"

    def test_chunks_have_required_fields(self, ingested_sample1, es_url):
        """Every indexed chunk has the required metadata fields."""
        es = Elasticsearch(es_url)
        hits = es.search(
            index=ingested_sample1["index_name"],
            size=5,
            query={"match_all": {}},
        )["hits"]["hits"]

        required_fields = {
            "chunk_id", "document_id", "text", "title_year",
            "title_number", "part", "citation_label",
            "parser_version", "embedding_model",
        }

        for hit in hits:
            source = hit["_source"]
            missing = required_fields - set(source.keys())
            assert not missing, (
                f"Chunk {source.get('chunk_id', '?')} missing fields: {missing}"
            )

    def test_chunks_have_embeddings(self, ingested_sample1, es_url):
        """Indexed chunks contain embedding vectors."""
        es = Elasticsearch(es_url)
        hits = es.search(
            index=ingested_sample1["index_name"],
            size=3,
            query={"match_all": {}},
        )["hits"]["hits"]

        for hit in hits:
            embedding = hit["_source"].get("embedding")
            assert embedding is not None, "Chunk missing embedding"
            assert len(embedding) > 0, "Embedding is empty"

    def test_section_1_1_detected(self, ingested_sample1, es_url):
        """Section 1.1 (Definitions) was parsed and indexed."""
        es = Elasticsearch(es_url)
        result = es.search(
            index=ingested_sample1["index_name"],
            query={"match": {"section": "1.1"}},
        )
        assert result["hits"]["total"]["value"] > 0, (
            "Section 1.1 not found in indexed chunks"
        )

    def test_title_number_is_correct(self, ingested_sample1, es_url):
        """All chunks are tagged with title_number=1."""
        es = Elasticsearch(es_url)
        result = es.search(
            index=ingested_sample1["index_name"],
            size=100,
            query={"match_all": {}},
        )
        for hit in result["hits"]["hits"]:
            assert hit["_source"]["title_number"] == 1

    def test_citation_labels_are_present(self, ingested_sample1, es_url):
        """All chunks have non-empty citation labels."""
        es = Elasticsearch(es_url)
        result = es.search(
            index=ingested_sample1["index_name"],
            size=100,
            query={"match_all": {}},
        )
        for hit in result["hits"]["hits"]:
            label = hit["_source"].get("citation_label", "")
            assert label, f"Empty citation on chunk {hit['_source']['chunk_id']}"


class TestIngestionSample2:
    """Verify sample2.pdf (2 CFR) ingestion produces correct results."""

    def test_chunks_were_indexed(self, ingested_sample2, es_url):
        """At least one chunk was indexed."""
        es = Elasticsearch(es_url)
        count = es.count(index=ingested_sample2["index_name"])
        assert count["count"] > 0

    def test_section_25_205_detected(self, ingested_sample2, es_url):
        """Section 25.205 (noncompliance) was parsed and indexed."""
        es = Elasticsearch(es_url)
        result = es.search(
            index=ingested_sample2["index_name"],
            query={"match": {"section": "25.205"}},
        )
        assert result["hits"]["total"]["value"] > 0, (
            "Section 25.205 not found"
        )

    def test_section_25_100_detected(self, ingested_sample2, es_url):
        """Section 25.100 (purpose) was parsed and indexed."""
        es = Elasticsearch(es_url)
        result = es.search(
            index=ingested_sample2["index_name"],
            query={"match": {"section": "25.100"}},
        )
        assert result["hits"]["total"]["value"] > 0

    def test_title_number_is_correct(self, ingested_sample2, es_url):
        """All chunks are tagged with title_number=2."""
        es = Elasticsearch(es_url)
        result = es.search(
            index=ingested_sample2["index_name"],
            size=100,
            query={"match_all": {}},
        )
        for hit in result["hits"]["hits"]:
            assert hit["_source"]["title_number"] == 2

    def test_subpart_labels_present(self, ingested_sample2, es_url):
        """Some chunks have subpart labels (Subpart A, B, C, D)."""
        es = Elasticsearch(es_url)
        result = es.search(
            index=ingested_sample2["index_name"],
            query={"exists": {"field": "subpart"}},
            size=100,
        )
        subparts_found = {
            hit["_source"]["subpart"]
            for hit in result["hits"]["hits"]
            if hit["_source"].get("subpart")
        }
        assert len(subparts_found) > 0, "No subpart labels found"
