"""Shared fixtures for worker unit tests."""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

# ---------------------------------------------------------------------------
# Ensure apps/worker is on sys.path so ``from src.xxx import ...`` resolves.
# Also add packages/shared_py in case domain code references it.
# ---------------------------------------------------------------------------
_REPO_ROOT = Path(__file__).resolve().parents[3]
_WORKER_ROOT = _REPO_ROOT / "apps" / "worker"
_SHARED_PY = _REPO_ROOT / "packages" / "shared_py"

for _p in (_WORKER_ROOT, _SHARED_PY):
    _str = str(_p)
    if _str not in sys.path:
        sys.path.insert(0, _str)

# ---------------------------------------------------------------------------
# Domain model imports (available after path setup)
# ---------------------------------------------------------------------------
from src.domain.models.chunk import Chunk  # noqa: E402
from src.domain.models.legal_node import LegalNode  # noqa: E402
from src.domain.ports.text_extractor import PageBlock  # noqa: E402
from src.infrastructure.parsing.heading_rules import HeadingLevel  # noqa: E402


# ---------------------------------------------------------------------------
# Fixtures — sample objects
# ---------------------------------------------------------------------------


@pytest.fixture
def sample_page_blocks() -> list[PageBlock]:
    """Three simple page blocks for testing parsers."""
    return [
        PageBlock(
            page_number=1,
            text="PART 1—DEFINITIONS\n\n§ 1.1 Definitions.\nAs used in this chapter, the term Director means the head.",
        ),
        PageBlock(
            page_number=2,
            text="§ 1.2 Scope.\nThis part applies to all entities.\n\n(a) Federal agencies.\n(b) State agencies.",
        ),
        PageBlock(
            page_number=3,
            text="PART 2—GENERAL PROVISIONS\n\n§ 2.1 Purpose.\nThe purpose of this part is to establish standards.",
        ),
    ]


@pytest.fixture
def sample_legal_tree() -> LegalNode:
    """A small LegalNode tree: root -> part -> 2 sections."""
    root = LegalNode(
        heading_level=HeadingLevel.ROOT, title="Doc root", page_start=1, page_end=3
    )
    part = LegalNode(
        heading_level=HeadingLevel.PART,
        title="PART 1—DEFINITIONS",
        part_number="1",
        page_start=1,
        page_end=2,
    )
    sec1 = LegalNode(
        heading_level=HeadingLevel.SECTION,
        title="§ 1.1 Definitions.",
        section_number="1.1",
        text="As used in this chapter.",
        page_start=1,
        page_end=1,
    )
    sec2 = LegalNode(
        heading_level=HeadingLevel.SECTION,
        title="§ 1.2 Scope.",
        section_number="1.2",
        text="This part applies.",
        page_start=2,
        page_end=2,
    )
    root.add_child(part)
    part.add_child(sec1)
    part.add_child(sec2)
    return root


@pytest.fixture
def make_chunk():
    """Factory fixture that builds a Chunk with sensible defaults."""

    def _make(
        chunk_id: str = "chunk-1",
        text: str = "Some legal text here.",
        document_id: str = "doc-1",
        section: str = "1.1",
        **overrides,
    ) -> Chunk:
        defaults = dict(
            chunk_id=chunk_id,
            parent_section_id="sec-1",
            text=text,
            document_id=document_id,
            source_filename="title1.pdf",
            title_year=2024,
            title_number=1,
            part="1",
            subpart="",
            section=section,
            appendix="",
            page_start=1,
            page_end=1,
            citation_label="1 CFR § 1.1",
            embedding_model="text-embedding-3-small",
            parser_version="1.0.0",
            embedding=None,
        )
        defaults.update(overrides)
        return Chunk(**defaults)

    return _make


@pytest.fixture
def mock_embedder():
    """Mock Embedder port that returns fixed-length vectors."""
    embedder = MagicMock()
    embedder.model_name.return_value = "text-embedding-3-small"
    embedder.embed_texts.side_effect = lambda texts: [[0.1, 0.2, 0.3] for _ in texts]
    return embedder


@pytest.fixture
def mock_chunk_index():
    """Mock ChunkIndex port."""
    idx = MagicMock()
    idx.index_chunks.return_value = 5
    idx.delete_by_document.return_value = 3
    return idx


@pytest.fixture
def mock_registry():
    """Mock DocumentRegistry port."""
    reg = MagicMock()
    reg.get.return_value = None
    return reg


@pytest.fixture
def mock_object_store():
    """Mock ObjectStore port."""
    store = MagicMock()
    store.exists.return_value = True
    store.download.return_value = "/tmp/test.pdf"
    store.upload.return_value = "bucket/test.pdf"
    return store
