"""Shared fixtures for integration tests.

These tests run against live infrastructure (Elasticsearch, PostgreSQL,
Redis, MinIO) and optionally a live API server.
"""

import os
import sys
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
_SHARED = _REPO_ROOT / "packages" / "shared_py"
if str(_SHARED) not in sys.path:
    sys.path.insert(0, str(_SHARED))


def _env_or_default(key: str, default: str) -> str:
    return os.environ.get(key, default)


@pytest.fixture(scope="session")
def es_url():
    """Elasticsearch URL for integration tests."""
    return _env_or_default("ELASTICSEARCH_URL", "http://localhost:9200")


@pytest.fixture(scope="session")
def pg_dsn():
    """PostgreSQL DSN for integration tests."""
    return _env_or_default(
        "POSTGRES_DSN",
        "postgresql://nextlex:nextlex@localhost:5434/nextlex",
    )


@pytest.fixture(scope="session")
def redis_url():
    """Redis URL for integration tests."""
    return _env_or_default("REDIS_URL", "redis://localhost:6379/0")


@pytest.fixture(scope="session")
def minio_endpoint():
    """MinIO endpoint for integration tests."""
    return _env_or_default("MINIO_ENDPOINT", "localhost:9000")


@pytest.fixture(scope="session")
def minio_access_key():
    """MinIO access key."""
    return _env_or_default("MINIO_ACCESS_KEY", "minioadmin")


@pytest.fixture(scope="session")
def minio_secret_key():
    """MinIO secret key."""
    return _env_or_default("MINIO_SECRET_KEY", "minioadmin")


@pytest.fixture(scope="session")
def api_base_url():
    """Base URL for the running API server."""
    return _env_or_default("API_BASE_URL", "http://localhost:8000")


@pytest.fixture(scope="session")
def samples_dir():
    """Path to the Samples directory containing test PDFs."""
    return _REPO_ROOT / "Samples"
