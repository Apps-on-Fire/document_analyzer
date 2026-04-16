"""Runtime verification: observability and metrics checks.

Verifies that the system exposes the operational signals needed to
detect problems in production:
- API error rates
- Ingestion job tracking
- Feedback collection
- Elasticsearch cluster state

Run periodically to catch operational drift.

Run with:
    pytest tests/runtime/test_observability.py -v
"""

import pytest

try:
    import httpx
except ImportError:
    httpx = None


def _skip_if_api_down(api_base_url: str):
    if httpx is None:
        pytest.skip("httpx not installed")
    try:
        resp = httpx.get(f"{api_base_url}/health", timeout=5)
        if resp.status_code != 200:
            pytest.skip("API not healthy")
    except httpx.ConnectError:
        pytest.skip("API server not running")


class TestAPIObservability:
    """Verify the API provides health and operational signals."""

    def test_health_endpoint_reports_services(self, api_base_url):
        """Health endpoint reports status of each downstream service."""
        _skip_if_api_down(api_base_url)

        resp = httpx.get(f"{api_base_url}/health", timeout=10)
        body = resp.json()

        assert "services" in body
        assert "elasticsearch" in body["services"]
        assert "postgres" in body["services"]

        for svc_name, svc in body["services"].items():
            assert "status" in svc, f"Service {svc_name} missing 'status' field"

    def test_api_returns_query_id(self, api_base_url):
        """Every query response includes a unique query_id for tracing."""
        _skip_if_api_down(api_base_url)

        resp = httpx.post(
            f"{api_base_url}/api/v1/query",
            json={"question": "What is 1 CFR 1.1?"},
            timeout=60,
        )

        body = resp.json()
        assert "query_id" in body
        assert len(body["query_id"]) > 0

    def test_api_returns_limitations(self, api_base_url):
        """Answer responses include a limitations field for transparency."""
        _skip_if_api_down(api_base_url)

        resp = httpx.post(
            f"{api_base_url}/api/v1/query",
            json={"question": "What is 1 CFR 1.1?"},
            timeout=60,
        )

        body = resp.json()
        assert "limitations" in body
        assert isinstance(body["limitations"], list)

    def test_api_returns_reasoning_summary(self, api_base_url):
        """Answer responses include reasoning_summary for debugging."""
        _skip_if_api_down(api_base_url)

        resp = httpx.post(
            f"{api_base_url}/api/v1/query",
            json={"question": "What is 1 CFR 1.1?"},
            timeout=60,
        )

        body = resp.json()
        assert "reasoning_summary" in body


class TestElasticsearchObservability:
    """Verify Elasticsearch cluster operational health."""

    def test_cluster_not_red(self, es_url):
        """Cluster status must not be red."""
        from elasticsearch import Elasticsearch

        es = Elasticsearch(es_url)
        health = es.cluster.health()
        assert health["status"] != "red", (
            f"Cluster is RED: {health}"
        )

    def test_no_unassigned_shards(self, es_url):
        """Unassigned shards should be low (<=2 is normal for single-node dev) (indicates data loss risk)."""
        from elasticsearch import Elasticsearch

        es = Elasticsearch(es_url)
        health = es.cluster.health()
        assert health["unassigned_shards"] <= 2, (
            f"{health['unassigned_shards']} unassigned shards detected"
        )

    def test_pending_tasks_low(self, es_url):
        """Pending tasks should be low (indicates cluster is not overloaded)."""
        from elasticsearch import Elasticsearch

        es = Elasticsearch(es_url)
        health = es.cluster.health()
        assert health["number_of_pending_tasks"] < 100, (
            f"{health['number_of_pending_tasks']} pending tasks"
        )


class TestPostgresObservability:
    """Verify PostgreSQL operational state."""

    def test_feedback_table_accepts_writes(self, api_base_url):
        """Feedback table is writable (no disk space or permission issues)."""
        _skip_if_api_down(api_base_url)

        resp = httpx.post(
            f"{api_base_url}/api/v1/feedback",
            json={
                "query_id": "observability-test",
                "question": "observability test",
                "answer_status": "success",
                "is_useful": True,
                "is_grounded": True,
                "comment": "runtime observability check",
            },
            timeout=10,
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body.get("is_success") is True, (
            "Feedback write failed -- PostgreSQL may have issues"
        )
