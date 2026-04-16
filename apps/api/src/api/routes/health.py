"""Health check endpoint.

Reports the connectivity status of downstream services (Elasticsearch,
PostgreSQL) so orchestration tools can determine readiness.
"""

import logging

from elasticsearch import Elasticsearch
from fastapi import APIRouter

from src.api.dependencies import _get_cached_settings

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


def _check_elasticsearch(url: str) -> dict:
    """Ping Elasticsearch and return a status dict.

    Args:
        url: The Elasticsearch cluster URL.

    Returns:
        A dict with ``status`` ("healthy" or "unhealthy") and optional ``error``.
    """
    try:
        es = Elasticsearch(url)
        is_available = es.ping()
        if is_available:
            return {"status": "healthy"}
        return {"status": "unhealthy", "error": "ping returned false"}
    except Exception as exc:
        return {"status": "unhealthy", "error": str(exc)}


def _check_postgres(dsn: str) -> dict:
    """Attempt a lightweight PostgreSQL connection check.

    Args:
        dsn: The PostgreSQL connection string.

    Returns:
        A dict with ``status`` ("healthy" or "unhealthy") and optional ``error``.
    """
    try:
        import psycopg2

        conn = psycopg2.connect(dsn, connect_timeout=3)
        conn.close()
        return {"status": "healthy"}
    except Exception as exc:
        return {"status": "unhealthy", "error": str(exc)}


@router.get("/health")
def health_check() -> dict:
    """Return the health status of all downstream services.

    Returns:
        A JSON object with overall status and per-service details.
    """
    cfg = _get_cached_settings()

    es_status = _check_elasticsearch(cfg["elasticsearch_url"])
    pg_status = _check_postgres(cfg["postgres_dsn"])

    services = {
        "elasticsearch": es_status,
        "postgres": pg_status,
    }

    is_all_healthy = all(svc["status"] == "healthy" for svc in services.values())
    overall = "healthy" if is_all_healthy else "degraded"

    return {"status": overall, "services": services}
