"""Tests for health check endpoint."""

from unittest.mock import MagicMock, patch

from src.api.routes.health import _check_elasticsearch, _check_postgres


class TestCheckElasticsearch:
    """Tests for the Elasticsearch health probe."""

    @patch("src.api.routes.health.Elasticsearch")
    def test_healthy(self, mock_es_class):
        """Ping returning True yields healthy status."""
        mock_es = MagicMock()
        mock_es.ping.return_value = True
        mock_es_class.return_value = mock_es

        result = _check_elasticsearch("http://localhost:9200")

        assert result == {"status": "healthy"}

    @patch("src.api.routes.health.Elasticsearch")
    def test_ping_false(self, mock_es_class):
        """Ping returning False yields unhealthy status."""
        mock_es = MagicMock()
        mock_es.ping.return_value = False
        mock_es_class.return_value = mock_es

        result = _check_elasticsearch("http://localhost:9200")

        assert result["status"] == "unhealthy"
        assert "ping returned false" in result["error"]

    @patch("src.api.routes.health.Elasticsearch")
    def test_exception(self, mock_es_class):
        """Exception during ping yields unhealthy with error message."""
        mock_es_class.side_effect = ConnectionError("refused")

        result = _check_elasticsearch("http://localhost:9200")

        assert result["status"] == "unhealthy"
        assert "refused" in result["error"]


class TestCheckPostgres:
    """Tests for the PostgreSQL health probe."""

    @patch("psycopg2.connect")
    def test_healthy(self, mock_connect):
        """Successful connection yields healthy status."""
        mock_conn = MagicMock()
        mock_connect.return_value = mock_conn

        result = _check_postgres("postgresql://test")

        assert result == {"status": "healthy"}
        mock_conn.close.assert_called_once()

    @patch("psycopg2.connect")
    def test_exception(self, mock_connect):
        """Connection failure yields unhealthy with error message."""
        mock_connect.side_effect = Exception("connection refused")

        result = _check_postgres("postgresql://test")

        assert result["status"] == "unhealthy"
        assert "connection refused" in result["error"]


class TestHealthEndpoint:
    """Tests for the /health route handler."""

    @patch("src.api.routes.health._check_postgres")
    @patch("src.api.routes.health._check_elasticsearch")
    @patch("src.api.routes.health._get_cached_settings")
    def test_all_healthy(self, mock_settings, mock_es_check, mock_pg_check):
        """Both services healthy yields overall healthy."""
        mock_settings.return_value = {
            "elasticsearch_url": "http://es:9200",
            "postgres_dsn": "postgresql://pg",
        }
        mock_es_check.return_value = {"status": "healthy"}
        mock_pg_check.return_value = {"status": "healthy"}

        from src.api.routes.health import health_check

        result = health_check()

        assert result["status"] == "healthy"
        assert result["services"]["elasticsearch"]["status"] == "healthy"
        assert result["services"]["postgres"]["status"] == "healthy"

    @patch("src.api.routes.health._check_postgres")
    @patch("src.api.routes.health._check_elasticsearch")
    @patch("src.api.routes.health._get_cached_settings")
    def test_es_down(self, mock_settings, mock_es_check, mock_pg_check):
        """ES unhealthy yields overall degraded."""
        mock_settings.return_value = {
            "elasticsearch_url": "http://es:9200",
            "postgres_dsn": "postgresql://pg",
        }
        mock_es_check.return_value = {"status": "unhealthy", "error": "down"}
        mock_pg_check.return_value = {"status": "healthy"}

        from src.api.routes.health import health_check

        result = health_check()

        assert result["status"] == "degraded"

    @patch("src.api.routes.health._check_postgres")
    @patch("src.api.routes.health._check_elasticsearch")
    @patch("src.api.routes.health._get_cached_settings")
    def test_pg_down(self, mock_settings, mock_es_check, mock_pg_check):
        """PG unhealthy yields overall degraded."""
        mock_settings.return_value = {
            "elasticsearch_url": "http://es:9200",
            "postgres_dsn": "postgresql://pg",
        }
        mock_es_check.return_value = {"status": "healthy"}
        mock_pg_check.return_value = {"status": "unhealthy", "error": "down"}

        from src.api.routes.health import health_check

        result = health_check()

        assert result["status"] == "degraded"

    @patch("src.api.routes.health._check_postgres")
    @patch("src.api.routes.health._check_elasticsearch")
    @patch("src.api.routes.health._get_cached_settings")
    def test_both_down(self, mock_settings, mock_es_check, mock_pg_check):
        """Both unhealthy yields overall degraded."""
        mock_settings.return_value = {
            "elasticsearch_url": "http://es:9200",
            "postgres_dsn": "postgresql://pg",
        }
        mock_es_check.return_value = {"status": "unhealthy", "error": "es down"}
        mock_pg_check.return_value = {"status": "unhealthy", "error": "pg down"}

        from src.api.routes.health import health_check

        result = health_check()

        assert result["status"] == "degraded"
        assert result["services"]["elasticsearch"]["status"] == "unhealthy"
        assert result["services"]["postgres"]["status"] == "unhealthy"
