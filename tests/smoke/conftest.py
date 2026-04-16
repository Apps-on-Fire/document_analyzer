"""Shared fixtures for smoke tests.

Smoke tests run end-to-end against the full live stack:
API + worker + Elasticsearch + PostgreSQL + Redis + MinIO.
"""

import os
import sys
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
_SHARED = _REPO_ROOT / "packages" / "shared_py"
_WORKER = _REPO_ROOT / "apps" / "worker"

for _p in (_SHARED, _WORKER):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))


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


@pytest.fixture(scope="session")
def pg_dsn():
    """PostgreSQL DSN."""
    return _env_or_default(
        "POSTGRES_DSN",
        "postgresql://nextlex:nextlex@localhost:5434/nextlex",
    )


@pytest.fixture(scope="session")
def samples_dir():
    """Path to the Samples directory with test PDFs."""
    return _REPO_ROOT / "Samples"


@pytest.fixture(scope="session")
def openai_api_key():
    """OpenAI API key from environment."""
    key = os.environ.get("OPENAI_API_KEY", "")
    if not key:
        try:
            from dotenv import load_dotenv

            load_dotenv(_REPO_ROOT / ".env")
            key = os.environ.get("OPENAI_API_KEY", "")
        except ImportError:
            pass
    return key
