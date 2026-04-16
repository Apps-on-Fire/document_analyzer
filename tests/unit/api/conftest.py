"""Shared fixtures for API unit tests."""

import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

# ---------------------------------------------------------------------------
# Path setup: allow ``from src.xxx import ...`` to resolve to apps/api/src
# ---------------------------------------------------------------------------
_API_DIR = Path(__file__).resolve().parents[3] / "apps" / "api"
if str(_API_DIR) not in sys.path:
    sys.path.insert(0, str(_API_DIR))

from src.domain.models.evidence import EvidenceChunk  # noqa: E402
from src.domain.models.query import LegalQuery  # noqa: E402
from src.domain.ports.feedback_store import FeedbackStore  # noqa: E402
from src.domain.ports.llm import LLMPort  # noqa: E402
from src.domain.ports.prompt_store import PromptStore  # noqa: E402
from src.domain.ports.retriever import Retriever  # noqa: E402


# ---------------------------------------------------------------------------
# Sample domain objects
# ---------------------------------------------------------------------------


def _make_evidence(
    chunk_id: str = "chunk-1",
    citation_label: str = "14 CFR 25.205(a)",
    text: str = "Sample regulatory text.",
    parent_section_id: str = "sec-1",
    score: float = 0.85,
    metadata: dict | None = None,
) -> EvidenceChunk:
    """Create an EvidenceChunk with sensible defaults."""
    return EvidenceChunk(
        chunk_id=chunk_id,
        citation_label=citation_label,
        text=text,
        parent_section_id=parent_section_id,
        score=score,
        metadata=metadata or {"title": 14, "part": "25"},
    )


@pytest.fixture()
def sample_evidence() -> list[EvidenceChunk]:
    """Three distinct evidence chunks with varying scores."""
    return [
        _make_evidence(chunk_id="chunk-1", score=0.9),
        _make_evidence(
            chunk_id="chunk-2", citation_label="14 CFR 25.205(b)", score=0.7
        ),
        _make_evidence(chunk_id="chunk-3", citation_label="14 CFR 91.103", score=0.4),
    ]


@pytest.fixture()
def single_evidence() -> EvidenceChunk:
    """A single evidence chunk."""
    return _make_evidence()


@pytest.fixture()
def sample_query() -> LegalQuery:
    """A basic legal query with no filters."""
    return LegalQuery(
        question="What is the wing-load requirement?",
        query_id="q-001",
    )


@pytest.fixture()
def mock_retriever() -> MagicMock:
    """A mock retriever returning two evidence chunks by default."""
    retriever = MagicMock(spec=Retriever)
    retriever.retrieve.return_value = [
        _make_evidence(chunk_id="chunk-1", score=0.9),
        _make_evidence(chunk_id="chunk-2", score=0.7),
    ]
    return retriever


@pytest.fixture()
def mock_llm() -> MagicMock:
    """A mock LLM returning valid JSON by default."""
    llm = MagicMock(spec=LLMPort)
    llm.generate.return_value = (
        '{"status":"success","answer_markdown":"Answer.",'
        '"citations":[{"chunk_id":"chunk-1","citation_label":"14 CFR 25.205(a)"}],'
        '"limitations":[],"reasoning_summary":"Reasoning."}'
    )
    return llm


@pytest.fixture()
def mock_prompt_store() -> MagicMock:
    """A mock prompt store with a simple template."""
    store = MagicMock(spec=PromptStore)
    store.get_active_version.return_value = "legal_qa_v1"
    store.load_charter.return_value = {
        "system_prompt_template": "You are a legal assistant.\n\n{evidence_block}",
    }
    return store


@pytest.fixture()
def mock_feedback_store() -> MagicMock:
    """A mock feedback store that succeeds by default."""
    store = MagicMock(spec=FeedbackStore)
    store.save_feedback.return_value = True
    return store
