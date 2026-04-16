"""Tests for the index_chunks service."""

from __future__ import annotations

from unittest.mock import MagicMock

from src.application.services.index_chunks import index_chunks


class TestIndexChunks:
    """Tests for index_chunks."""

    def test_normal_indexing(self, make_chunk, mock_chunk_index):
        """Chunks are delegated to the ChunkIndex port."""
        chunks = [make_chunk(chunk_id=f"c-{i}") for i in range(5)]
        mock_chunk_index.index_chunks.return_value = 5

        result = index_chunks(chunks, mock_chunk_index)
        assert result == 5
        mock_chunk_index.index_chunks.assert_called_once_with(chunks, "legal_chunks")

    def test_custom_index_name(self, make_chunk, mock_chunk_index):
        """Custom index name is passed through."""
        chunks = [make_chunk()]
        mock_chunk_index.index_chunks.return_value = 1

        result = index_chunks(chunks, mock_chunk_index, index_name="custom")
        assert result == 1
        mock_chunk_index.index_chunks.assert_called_once_with(chunks, "custom")

    def test_empty_chunk_list(self, mock_chunk_index):
        """Empty chunk list returns 0 and does not call index."""
        result = index_chunks([], mock_chunk_index)
        assert result == 0
        mock_chunk_index.index_chunks.assert_not_called()
