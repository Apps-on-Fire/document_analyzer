"""Tests for the generate_embeddings service."""

from __future__ import annotations

from unittest.mock import MagicMock

from src.application.services.generate_embeddings import generate_embeddings


class TestGenerateEmbeddings:
    """Tests for generate_embeddings."""

    def test_single_batch(self, make_chunk, mock_embedder):
        """Chunks within batch size are embedded in one call."""
        chunks = [make_chunk(chunk_id=f"c-{i}", text=f"Text {i}") for i in range(5)]
        result = generate_embeddings(chunks, mock_embedder)

        assert len(result) == 5
        for chunk in result:
            assert chunk.embedding == [0.1, 0.2, 0.3]
        mock_embedder.embed_texts.assert_called_once()

    def test_multiple_batches(self, make_chunk, mock_embedder):
        """Chunks exceeding batch size are split into multiple calls."""
        chunks = [make_chunk(chunk_id=f"c-{i}", text=f"Text {i}") for i in range(600)]
        result = generate_embeddings(chunks, mock_embedder)

        assert len(result) == 600
        # 600 chunks / 512 batch size = 2 calls
        assert mock_embedder.embed_texts.call_count == 2
        for chunk in result:
            assert chunk.embedding is not None

    def test_empty_chunk_list(self, mock_embedder):
        """Empty input returns empty list, no embedder calls."""
        result = generate_embeddings([], mock_embedder)
        assert result == []
        mock_embedder.embed_texts.assert_not_called()

    def test_embeddings_set_on_chunks(self, make_chunk):
        """Verify the embedding vectors are actually set on the chunk objects."""
        embedder = MagicMock()
        embedder.embed_texts.return_value = [[1.0, 2.0], [3.0, 4.0]]
        embedder.model_name.return_value = "test-model"

        chunks = [make_chunk(chunk_id="a"), make_chunk(chunk_id="b")]
        generate_embeddings(chunks, embedder)

        assert chunks[0].embedding == [1.0, 2.0]
        assert chunks[1].embedding == [3.0, 4.0]
