"""Level 1: Health check tests.

Verify that all infrastructure services are reachable and responding.
These are the simplest tests — they only confirm the stack is alive,
not that the logic is correct.

Run with:
    pytest tests/integration/test_health_checks.py -v
"""

import pytest
from elasticsearch import Elasticsearch


class TestElasticsearchHealth:
    """Verify Elasticsearch is reachable and healthy."""

    def test_ping(self, es_url):
        """Elasticsearch responds to ping."""
        es = Elasticsearch(es_url)
        assert es.ping(), f"Elasticsearch at {es_url} is not responding"

    def test_cluster_health(self, es_url):
        """Cluster health is green or yellow (not red)."""
        es = Elasticsearch(es_url)
        health = es.cluster.health()
        assert health["status"] in ("green", "yellow"), (
            f"Cluster health is {health['status']}"
        )

    def test_cluster_has_nodes(self, es_url):
        """At least one data node is available."""
        es = Elasticsearch(es_url)
        health = es.cluster.health()
        assert health["number_of_data_nodes"] >= 1


class TestPostgresHealth:
    """Verify PostgreSQL is reachable and the schema is initialized."""

    def test_connection(self, pg_dsn):
        """PostgreSQL accepts connections."""
        import psycopg2

        conn = psycopg2.connect(pg_dsn, connect_timeout=5)
        conn.close()

    def test_tables_exist(self, pg_dsn):
        """Expected tables were created by init.sql."""
        import psycopg2

        conn = psycopg2.connect(pg_dsn, connect_timeout=5)
        try:
            cur = conn.cursor()
            cur.execute(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema = 'public' ORDER BY table_name"
            )
            tables = {row[0] for row in cur.fetchall()}
        finally:
            conn.close()

        expected = {
            "documents",
            "ingestion_jobs",
            "prompt_versions",
            "eval_runs",
            "feedback",
        }
        missing = expected - tables
        assert not missing, f"Missing tables: {missing}"

    def test_can_query(self, pg_dsn):
        """A simple SELECT 1 query works."""
        import psycopg2

        conn = psycopg2.connect(pg_dsn, connect_timeout=5)
        try:
            cur = conn.cursor()
            cur.execute("SELECT 1")
            result = cur.fetchone()
            assert result == (1,)
        finally:
            conn.close()


class TestRedisHealth:
    """Verify Redis is reachable."""

    def test_ping(self, redis_url):
        """Redis responds to PING."""
        import redis

        client = redis.from_url(redis_url, socket_timeout=5)
        assert client.ping(), f"Redis at {redis_url} is not responding"

    def test_set_and_get(self, redis_url):
        """Can write and read a test key."""
        import redis

        client = redis.from_url(redis_url, socket_timeout=5)
        client.set("nextlex:health_check", "ok", ex=10)
        value = client.get("nextlex:health_check")
        assert value == b"ok"
        client.delete("nextlex:health_check")


class TestMinIOHealth:
    """Verify MinIO is reachable."""

    def test_connection(self, minio_endpoint, minio_access_key, minio_secret_key):
        """MinIO client can list buckets."""
        from minio import Minio

        client = Minio(
            minio_endpoint,
            access_key=minio_access_key,
            secret_key=minio_secret_key,
            secure=False,
        )
        buckets = client.list_buckets()
        assert isinstance(buckets, list)

    def test_create_and_remove_bucket(
        self, minio_endpoint, minio_access_key, minio_secret_key
    ):
        """Can create and remove a test bucket."""
        from minio import Minio

        client = Minio(
            minio_endpoint,
            access_key=minio_access_key,
            secret_key=minio_secret_key,
            secure=False,
        )
        test_bucket = "nextlex-health-check-test"
        if not client.bucket_exists(test_bucket):
            client.make_bucket(test_bucket)
        assert client.bucket_exists(test_bucket)
        client.remove_bucket(test_bucket)


class TestAPIHealth:
    """Verify the API server is reachable (requires API to be running)."""

    def test_health_endpoint(self, api_base_url):
        """GET /health returns 200 with healthy status."""
        import httpx

        try:
            resp = httpx.get(f"{api_base_url}/health", timeout=10)
        except httpx.ConnectError:
            pytest.skip("API server not running — skipping API health check")

        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] in ("healthy", "degraded")
        assert "services" in body

    def test_openapi_docs(self, api_base_url):
        """OpenAPI docs are served at /docs."""
        import httpx

        try:
            resp = httpx.get(f"{api_base_url}/docs", timeout=10)
        except httpx.ConnectError:
            pytest.skip("API server not running")

        assert resp.status_code == 200

    def test_api_services_healthy(self, api_base_url):
        """All services reported by /health are healthy."""
        import httpx

        try:
            resp = httpx.get(f"{api_base_url}/health", timeout=10)
        except httpx.ConnectError:
            pytest.skip("API server not running")

        body = resp.json()
        for service_name, service_status in body.get("services", {}).items():
            assert service_status["status"] == "healthy", (
                f"{service_name} is {service_status}"
            )
