"""Tests for the ingest_pdf job."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from src.domain.models.chunk import Chunk
from src.jobs.ingest_pdf import _chunks_to_llama_nodes, ingest_pdf


class TestChunksToLlamaNodes:
    """Tests for _chunks_to_llama_nodes conversion."""

    def test_with_embeddings(self, make_chunk):
        """Chunks with embeddings produce nodes with embeddings."""
        chunk = make_chunk(embedding=[0.1, 0.2, 0.3])
        nodes = _chunks_to_llama_nodes([chunk])
        assert len(nodes) == 1
        assert nodes[0].text == chunk.text
        assert nodes[0].id_ == chunk.chunk_id
        assert nodes[0].embedding == [0.1, 0.2, 0.3]
        assert nodes[0].metadata["document_id"] == chunk.document_id
        assert nodes[0].metadata["section"] == chunk.section
        assert nodes[0].metadata["citation_label"] == chunk.citation_label

    def test_without_embeddings(self, make_chunk):
        """Chunks without embeddings produce nodes without embeddings."""
        chunk = make_chunk(embedding=None)
        nodes = _chunks_to_llama_nodes([chunk])
        assert len(nodes) == 1
        # No embedding attribute set when None
        assert not hasattr(nodes[0], "embedding") or nodes[0].embedding is None

    def test_empty_list(self):
        """Empty chunk list produces empty node list."""
        assert _chunks_to_llama_nodes([]) == []

    def test_metadata_fields(self, make_chunk):
        """All expected metadata fields are present on the node."""
        chunk = make_chunk()
        nodes = _chunks_to_llama_nodes([chunk])
        meta = nodes[0].metadata
        expected_keys = {
            "document_id",
            "source_filename",
            "title_year",
            "title_number",
            "part",
            "subpart",
            "section",
            "appendix",
            "page_start",
            "page_end",
            "citation_label",
            "parser_version",
        }
        assert expected_keys.issubset(set(meta.keys()))


class TestIngestPdf:
    """Tests for the full ingest_pdf pipeline."""

    @patch("src.jobs.ingest_pdf.index_chunks", return_value=3)
    @patch("src.jobs.ingest_pdf.generate_embeddings")
    @patch("src.jobs.ingest_pdf.chunk_sections")
    @patch("src.jobs.ingest_pdf.build_legal_structure")
    @patch("src.jobs.ingest_pdf.normalize_page_text")
    @patch("src.jobs.ingest_pdf.extract_pdf_blocks")
    def test_full_pipeline(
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
        mock_registry,
    ):
        """All pipeline steps are called in order."""
        from src.domain.models.legal_node import LegalNode
        from src.domain.ports.text_extractor import PageBlock
        from src.infrastructure.parsing.heading_rules import HeadingLevel

        pages = [PageBlock(page_number=1, text="Content.")]
        mock_extract.return_value = pages
        mock_normalize.return_value = pages
        mock_build.return_value = LegalNode(
            heading_level=HeadingLevel.ROOT, title="root"
        )
        chunks = [make_chunk(chunk_id="c-1"), make_chunk(chunk_id="c-2")]
        mock_chunk.return_value = chunks
        mock_embed.return_value = chunks

        doc_id = ingest_pdf(
            pdf_path="/tmp/test.pdf",
            title_year=2024,
            title_number=1,
            embedder=mock_embedder,
            chunk_index=mock_chunk_index,
            registry=mock_registry,
            document_id="doc-1",
        )

        assert doc_id == "doc-1"
        mock_extract.assert_called_once()
        mock_normalize.assert_called_once()
        mock_build.assert_called_once()
        mock_chunk.assert_called_once()
        mock_embed.assert_called_once()
        mock_index.assert_called_once()
        # Registry status calls
        mock_registry.update_status.assert_any_call("doc-1", "processing")
        mock_registry.update_status.assert_any_call("doc-1", "completed")

    @patch("src.jobs.ingest_pdf.extract_pdf_blocks")
    def test_pipeline_failure_marks_failed(
        self,
        mock_extract,
        mock_embedder,
        mock_chunk_index,
        mock_registry,
    ):
        """Pipeline failure marks document as failed in registry."""
        mock_extract.side_effect = RuntimeError("extraction broke")

        with pytest.raises(RuntimeError):
            ingest_pdf(
                pdf_path="/tmp/test.pdf",
                title_year=2024,
                title_number=1,
                embedder=mock_embedder,
                chunk_index=mock_chunk_index,
                registry=mock_registry,
                document_id="doc-fail",
            )

        mock_registry.update_status.assert_any_call("doc-fail", "failed")

    @patch("src.jobs.ingest_pdf.index_chunks", return_value=0)
    @patch("src.jobs.ingest_pdf.generate_embeddings")
    @patch("src.jobs.ingest_pdf.chunk_sections", return_value=[])
    @patch("src.jobs.ingest_pdf.build_legal_structure")
    @patch("src.jobs.ingest_pdf.normalize_page_text")
    @patch("src.jobs.ingest_pdf.extract_pdf_blocks")
    def test_no_chunks_produced(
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
        """When no chunks are produced, embeddings and indexing are skipped."""
        from src.domain.models.legal_node import LegalNode
        from src.infrastructure.parsing.heading_rules import HeadingLevel

        mock_extract.return_value = []
        mock_normalize.return_value = []
        mock_build.return_value = LegalNode(
            heading_level=HeadingLevel.ROOT, title="root"
        )

        doc_id = ingest_pdf(
            pdf_path="/tmp/empty.pdf",
            title_year=2024,
            title_number=1,
            embedder=mock_embedder,
            chunk_index=mock_chunk_index,
        )
        assert doc_id  # UUID generated
        mock_embed.assert_not_called()
        mock_index.assert_not_called()

    @patch("src.jobs.ingest_pdf.index_chunks", return_value=1)
    @patch("src.jobs.ingest_pdf.generate_embeddings")
    @patch("src.jobs.ingest_pdf.chunk_sections")
    @patch("src.jobs.ingest_pdf.build_legal_structure")
    @patch("src.jobs.ingest_pdf.normalize_page_text")
    @patch("src.jobs.ingest_pdf.extract_pdf_blocks")
    def test_no_registry(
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
        """Pipeline works without a registry (registry=None)."""
        from src.domain.models.legal_node import LegalNode
        from src.infrastructure.parsing.heading_rules import HeadingLevel

        mock_extract.return_value = []
        mock_normalize.return_value = []
        mock_build.return_value = LegalNode(
            heading_level=HeadingLevel.ROOT, title="root"
        )
        mock_chunk.return_value = [make_chunk()]
        mock_embed.return_value = [make_chunk()]

        doc_id = ingest_pdf(
            pdf_path="/tmp/test.pdf",
            title_year=2024,
            title_number=1,
            embedder=mock_embedder,
            chunk_index=mock_chunk_index,
            registry=None,
        )
        assert doc_id  # UUID auto-generated
