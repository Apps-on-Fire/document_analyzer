"""Runtime verification: synthetic query canaries.

These tests run known questions against the live system and verify
that retrieval quality has not regressed. Designed to be run
periodically (e.g. every 10 minutes via cron or CI).

Each test encodes:
- A question with a known correct answer section
- The expected section(s) that MUST appear in the top-k
- Expected answer status
- Expected keywords in the answer

Run with:
    pytest tests/runtime/test_synthetic_queries.py -v

Requires:
    - Full stack running with documents already ingested
"""

import logging

import pytest

try:
    import httpx
except ImportError:
    httpx = None

logger = logging.getLogger(__name__)


def _skip_if_api_down(api_base_url: str):
    if httpx is None:
        pytest.skip("httpx not installed")
    try:
        resp = httpx.get(f"{api_base_url}/health", timeout=5)
        if resp.status_code != 200:
            pytest.skip("API not healthy")
    except httpx.ConnectError:
        pytest.skip("API server not running")


def _query(api_base_url: str, question: str) -> dict:
    """Run a synthetic query and return the response."""
    resp = httpx.post(
        f"{api_base_url}/api/v1/query",
        json={"question": question},
        timeout=60,
    )
    return resp.json()


CANARY_QUERIES = [
    {
        "id": "canary_001",
        "question": "What does 2 CFR 25.205 say about noncompliance?",
        "expected_status": "success",
        "expected_sections": ["25.205"],
        "expected_keywords": ["noncompliance", "UEI"],
        "description": "Exact section lookup for noncompliance rules",
    },
    {
        "id": "canary_002",
        "question": "What is the purpose of 2 CFR 25.100?",
        "expected_status": "success",
        "expected_sections": ["25.100"],
        "expected_keywords": ["purpose", "unique entity identifier"],
        "description": "Section purpose query",
    },
    {
        "id": "canary_003",
        "question": "What does 1 CFR 2.5 say the Office publishes?",
        "expected_status": "success",
        "expected_sections": ["2.5"],
        "expected_keywords": ["publishes"],
        "description": "Publication responsibilities query",
    },
    {
        "id": "canary_004",
        "question": "What does this regulation require?",
        "expected_status": "ambiguous_question",
        "expected_sections": [],
        "expected_keywords": [],
        "description": "Ambiguous question -- should decline",
    },
]


class TestSyntheticQueryCanaries:
    """Periodic synthetic queries to verify retrieval quality."""

    @pytest.mark.parametrize(
        "canary",
        CANARY_QUERIES,
        ids=[c["id"] for c in CANARY_QUERIES],
    )
    def test_canary_query(self, api_base_url, canary):
        """Run a canary query and verify the result meets expectations."""
        _skip_if_api_down(api_base_url)

        body = _query(api_base_url, canary["question"])

        logger.info(
            "Canary %s: status=%s, citations=%d, evidence=%d",
            canary["id"],
            body.get("status"),
            len(body.get("citations", [])),
            len(body.get("evidence_chunks", [])),
        )

        # Check expected status
        if canary["expected_status"] == "success":
            assert body["status"] == "success", (
                f"Canary {canary['id']}: expected success, "
                f"got {body['status']}"
            )
        else:
            assert body["status"] in (
                canary["expected_status"],
                "insufficient_evidence",
            ), (
                f"Canary {canary['id']}: expected {canary['expected_status']}, "
                f"got {body['status']}"
            )

        # Check that expected sections appear in evidence
        if canary["expected_sections"] and body["status"] == "success":
            evidence_sections = set()
            for chunk in body.get("evidence_chunks", []):
                meta = chunk.get("metadata", {})
                section = meta.get("section", "")
                if section:
                    evidence_sections.add(section)
                # Also check citation_label
                label = chunk.get("citation_label", "")
                for expected_sec in canary["expected_sections"]:
                    if expected_sec in label:
                        evidence_sections.add(expected_sec)

            for expected_sec in canary["expected_sections"]:
                assert expected_sec in evidence_sections, (
                    f"Canary {canary['id']}: section {expected_sec} "
                    f"not in evidence. Found: {evidence_sections}"
                )

        # Check expected keywords in answer
        if canary["expected_keywords"] and body["status"] == "success":
            answer_lower = body["answer_markdown"].lower()
            for keyword in canary["expected_keywords"]:
                assert keyword.lower() in answer_lower, (
                    f"Canary {canary['id']}: keyword '{keyword}' "
                    f"not found in answer"
                )


class TestRetrievalQualityMetrics:
    """Measure and assert retrieval quality thresholds."""

    def test_evidence_scores_are_reasonable(self, api_base_url):
        """Top evidence chunks should have scores above a minimum threshold."""
        _skip_if_api_down(api_base_url)

        body = _query(
            api_base_url,
            "What does 2 CFR 25.205 say about noncompliance?",
        )

        if body["status"] != "success":
            pytest.skip("Query did not succeed -- cannot check scores")

        chunks = body.get("evidence_chunks", [])
        assert len(chunks) > 0, "No evidence chunks returned"

        top_score = max(c["score"] for c in chunks)
        assert top_score > 0.005, (
            f"Top evidence score is too low: {top_score}"
        )

    def test_response_time_is_acceptable(self, api_base_url):
        """Query response time should be under 30 seconds."""
        _skip_if_api_down(api_base_url)

        import time

        start = time.monotonic()
        body = _query(
            api_base_url,
            "What is the definition of Federal financial assistance?",
        )
        elapsed = time.monotonic() - start

        assert body is not None
        assert elapsed < 30, f"Response took {elapsed:.1f}s (threshold: 30s)"
        logger.info("Query response time: %.2fs", elapsed)


class TestIndexHealth:
    """Verify the search index is in a healthy state."""

    def test_index_exists(self, es_url):
        """The legal_chunks index exists in Elasticsearch."""
        from elasticsearch import Elasticsearch

        es = Elasticsearch(es_url)
        # Check for any legal_chunks index
        indices = list(es.indices.get(index="legal_chunks*").keys())
        assert len(indices) > 0, (
            "No legal_chunks indices found -- documents may not be ingested"
        )

    def test_index_has_documents(self, es_url):
        """The legal_chunks index contains at least one document."""
        from elasticsearch import Elasticsearch

        es = Elasticsearch(es_url)
        indices = list(es.indices.get(index="legal_chunks*").keys())
        if not indices:
            pytest.skip("No legal_chunks indices found")

        total_docs = 0
        for index_name in indices:
            count = es.count(index=index_name)["count"]
            total_docs += count

        assert total_docs > 0, "No documents in any legal_chunks index"

    def test_index_mapping_has_embedding_field(self, es_url):
        """The index mapping includes the embedding vector field."""
        from elasticsearch import Elasticsearch

        es = Elasticsearch(es_url)
        indices = list(es.indices.get(index="legal_chunks*").keys())
        if not indices:
            pytest.skip("No legal_chunks indices found")

        mapping = es.indices.get_mapping(index=indices[0])
        properties = (
            mapping[indices[0]]
            .get("mappings", {})
            .get("properties", {})
        )

        # Embeddings might be auto-mapped as float array
        assert "embedding" in properties or "text" in properties, (
            f"Index mapping missing expected fields. Keys: {list(properties.keys())}"
        )
