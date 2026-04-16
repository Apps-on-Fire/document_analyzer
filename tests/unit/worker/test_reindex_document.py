"""Tests for the reindex_document job."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from src.jobs.reindex_document import reindex_document


class TestReindexDocument:
    """Tests for reindex_document."""

    @patch("src.jobs.reindex_document.index_chunks", return_value=3)
    @patch("src.jobs.reindex_document.generate_embeddings")
    @patch("src.jobs.reindex_document.chunk_sections")
    @patch("src.jobs.reindex_document.build_legal_structure")
    @patch("src.jobs.reindex_document.normalize_page_text")
    @patch("src.jobs.reindex_document.extract_pdf_blocks")
    def test_full_reindex(
        self,
        mock_extract,
        mock_normalize,
        mock_build,
        mock_chunk,
        mock_embed,
        mock_index,
        make_chunk,
        mock_embedder,
        mock_chunk_index,
    ):
        """Re-indexing deletes old chunks, rebuilds, and indexes."""
        from src.domain.models.legal_node import LegalNode
        from src.infrastructure.parsing.heading_rules import HeadingLevel

        mock_extract.return_value = []
        mock_normalize.return_value = []
        mock_build.return_value = LegalNode(
            heading_level=HeadingLevel.ROOT, title="root"
        )
        chunks = [make_chunk(chunk_id="c-1")]
        mock_chunk.return_value = chunks
        mock_embed.return_value = chunks
        mock_chunk_index.delete_by_document.return_value = 2

        result = reindex_document(
            pdf_path="/tmp/test.pdf",
            document_id="doc-1",
            title_year=2024,
            title_number=1,
            embedder=mock_embedder,
            chunk_index=mock_chunk_index,
        )

        assert result == 3
        mock_chunk_index.delete_by_document.assert_called_once_with(
            "doc-1", "legal_chunks"
        )
        mock_embed.assert_called_once()
        mock_index.assert_called_once()

    @patch("src.jobs.reindex_document.index_chunks")
    @patch("src.jobs.reindex_document.generate_embeddings")
    @patch("src.jobs.reindex_document.chunk_sections", return_value=[])
    @patch("src.jobs.reindex_document.build_legal_structure")
    @patch("src.jobs.reindex_document.normalize_page_text")
    @patch("src.jobs.reindex_document.extract_pdf_blocks")
    def test_no_chunks_returns_zero(
        self,
        mock_extract,
        mock_normalize,
        mock_build,
        mock_chunk,
        mock_embed,
        mock_index,
        mock_embedder,
        mock_chunk_index,
    ):
        """When no chunks are produced, returns 0 and skips embed/index."""
        from src.domain.models.legal_node import LegalNode
        from src.infrastructure.parsing.heading_rules import HeadingLevel

        mock_extract.return_value = []
        mock_normalize.return_value = []
        mock_build.return_value = LegalNode(
            heading_level=HeadingLevel.ROOT, title="root"
        )
        mock_chunk_index.delete_by_document.return_value = 0

        result = reindex_document(
            pdf_path="/tmp/test.pdf",
            document_id="doc-1",
            title_year=2024,
            title_number=1,
            embedder=mock_embedder,
            chunk_index=mock_chunk_index,
        )

        assert result == 0
        mock_embed.assert_not_called()
        mock_index.assert_not_called()

    @patch("src.jobs.reindex_document.index_chunks", return_value=1)
    @patch("src.jobs.reindex_document.generate_embeddings")
    @patch("src.jobs.reindex_document.chunk_sections")
    @patch("src.jobs.reindex_document.build_legal_structure")
    @patch("src.jobs.reindex_document.normalize_page_text")
    @patch("src.jobs.reindex_document.extract_pdf_blocks")
    def test_custom_index_name(
        self,
        mock_extract,
        mock_normalize,
        mock_build,
        mock_chunk,
        mock_embed,
        mock_index,
        make_chunk,
        mock_embedder,
        mock_chunk_index,
    ):
        """Custom index_name is passed to delete and index operations."""
        from src.domain.models.legal_node import LegalNode
        from src.infrastructure.parsing.heading_rules import HeadingLevel

        mock_extract.return_value = []
        mock_normalize.return_value = []
        mock_build.return_value = LegalNode(
            heading_level=HeadingLevel.ROOT, title="root"
        )
        mock_chunk.return_value = [make_chunk()]
        mock_embed.return_value = [make_chunk()]
        mock_chunk_index.delete_by_document.return_value = 0

        reindex_document(
            pdf_path="/tmp/test.pdf",
            document_id="doc-1",
            title_year=2024,
            title_number=1,
            embedder=mock_embedder,
            chunk_index=mock_chunk_index,
            index_name="custom_index",
        )

        mock_chunk_index.delete_by_document.assert_called_once_with(
            "doc-1", "custom_index"
        )
        mock_index.assert_called_once()
