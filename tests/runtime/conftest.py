"""Shared fixtures for runtime verification tests.

Runtime tests are designed to run periodically against a live system
to detect quality regressions in retrieval, grounding, and failure modes.
"""

import os

import pytest


def _env_or_default(key: str, default: str) -> str:
    return os.environ.get(key, default)


@pytest.fixture(scope="session")
def api_base_url():
    """Base URL for the running API server."""
    return _env_or_default("API_BASE_URL", "http://localhost:8000")


@pytest.fixture(scope="session")
def es_url():
    """Elasticsearch URL."""
    return _env_or_default("ELASTICSEARCH_URL", "http://localhost:9200")
