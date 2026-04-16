"""Tests for infrastructure adapter implementations."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest


# ── OpenAIEmbedder ──────────────────────────────────────────────────────


class TestOpenAIEmbedder:
    """Tests for the OpenAI embedder adapter."""

    @patch("src.infrastructure.embeddings.openai_embedder.OpenAI")
    def test_embed_texts_single_batch(self, mock_openai_cls):
        """Texts within max batch size are sent in one request."""
        from src.infrastructure.embeddings.openai_embedder import OpenAIEmbedder

        mock_client = MagicMock()
        mock_openai_cls.return_value = mock_client

        item1 = MagicMock()
        item1.embedding = [0.1, 0.2]
        item2 = MagicMock()
        item2.embedding = [0.3, 0.4]
        mock_response = MagicMock()
        mock_response.data = [item1, item2]
        mock_client.embeddings.create.return_value = mock_response

        embedder = OpenAIEmbedder(api_key="test-key")
        result = embedder.embed_texts(["hello", "world"])

        assert result == [[0.1, 0.2], [0.3, 0.4]]
        mock_client.embeddings.create.assert_called_once()

    @patch("src.infrastructure.embeddings.openai_embedder.OpenAI")
    def test_model_name(self, mock_openai_cls):
        """model_name returns the configured model."""
        from src.infrastructure.embeddings.openai_embedder import OpenAIEmbedder

        embedder = OpenAIEmbedder(api_key="key", embedding_model="custom-model")
        assert embedder.model_name() == "custom-model"

    @patch("src.infrastructure.embeddings.openai_embedder.OpenAI")
    def test_embed_texts_batching(self, mock_openai_cls):
        """Texts exceeding max batch size are split into sub-batches."""
        from src.infrastructure.embeddings.openai_embedder import (
            OpenAIEmbedder,
            _MAX_BATCH_SIZE,
        )

        mock_client = MagicMock()
        mock_openai_cls.return_value = mock_client

        def create_response(**kwargs):
            batch = kwargs["input"]
            resp = MagicMock()
            items = []
            for _ in batch:
                item = MagicMock()
                item.embedding = [1.0]
                items.append(item)
            resp.data = items
            return resp

        mock_client.embeddings.create.side_effect = create_response

        embedder = OpenAIEmbedder(api_key="key")
        texts = [f"text-{i}" for i in range(_MAX_BATCH_SIZE + 10)]
        result = embedder.embed_texts(texts)

        assert len(result) == _MAX_BATCH_SIZE + 10
        assert mock_client.embeddings.create.call_count == 2


# ── ElasticsearchChunkIndex ─────────────────────────────────────────────


class TestElasticsearchChunkIndex:
    """Tests for the Elasticsearch chunk index adapter."""

    @patch("src.infrastructure.search.elasticsearch_chunk_index.Elasticsearch")
    def test_chunk_to_doc(self, mock_es_cls):
        """_chunk_to_doc converts a Chunk to a dict with all fields."""
        from src.infrastructure.search.elasticsearch_chunk_index import _chunk_to_doc
        from src.domain.models.chunk import Chunk

        chunk = Chunk(
            chunk_id="c-1",
            parent_section_id="s-1",
            text="Test text.",
            document_id="doc-1",
            source_filename="test.pdf",
            title_year=2024,
            title_number=1,
            part="1",
            subpart="",
            section="1.1",
            appendix="",
            page_start=1,
            page_end=2,
            citation_label="1 CFR § 1.1",
            embedding_model="model",
            parser_version="1.0.0",
            embedding=[0.1, 0.2],
        )
        doc = _chunk_to_doc(chunk)
        assert doc["chunk_id"] == "c-1"
        assert doc["text"] == "Test text."
        assert doc["embedding"] == [0.1, 0.2]
        assert doc["document_id"] == "doc-1"

    @patch("src.infrastructure.search.elasticsearch_chunk_index.bulk")
    @patch("src.infrastructure.search.elasticsearch_chunk_index.Elasticsearch")
    def test_index_chunks(self, mock_es_cls, mock_bulk, make_chunk):
        """index_chunks calls bulk with correct actions."""
        from src.infrastructure.search.elasticsearch_chunk_index import (
            ElasticsearchChunkIndex,
        )

        mock_bulk.return_value = (2, [])
        idx = ElasticsearchChunkIndex(hosts=["http://localhost:9200"])
        chunks = [make_chunk(chunk_id="c-1"), make_chunk(chunk_id="c-2")]
        result = idx.index_chunks(chunks, "test_index")

        assert result == 2
        mock_bulk.assert_called_once()

    @patch("src.infrastructure.search.elasticsearch_chunk_index.bulk")
    @patch("src.infrastructure.search.elasticsearch_chunk_index.Elasticsearch")
    def test_index_chunks_with_errors(self, mock_es_cls, mock_bulk, make_chunk):
        """Errors from bulk are logged but do not raise."""
        from src.infrastructure.search.elasticsearch_chunk_index import (
            ElasticsearchChunkIndex,
        )

        mock_bulk.return_value = (1, [{"index": {"error": "some error"}}])
        idx = ElasticsearchChunkIndex(hosts=["http://localhost:9200"])
        result = idx.index_chunks([make_chunk()], "test_index")
        assert result == 1

    @patch("src.infrastructure.search.elasticsearch_chunk_index.Elasticsearch")
    def test_delete_by_document(self, mock_es_cls):
        """delete_by_document sends correct query and returns count."""
        from src.infrastructure.search.elasticsearch_chunk_index import (
            ElasticsearchChunkIndex,
        )

        mock_client = MagicMock()
        mock_es_cls.return_value = mock_client
        mock_client.delete_by_query.return_value = {"deleted": 5}

        idx = ElasticsearchChunkIndex(hosts=["http://localhost:9200"])
        result = idx.delete_by_document("doc-1", "test_index")

        assert result == 5
        mock_client.delete_by_query.assert_called_once()


# ── MinIOStore ──────────────────────────────────────────────────────────


class TestMinIOStore:
    """Tests for the MinIO object store adapter."""

    @patch("src.infrastructure.storage.minio_store.Minio")
    def test_upload_creates_bucket_if_missing(self, mock_minio_cls):
        """Upload creates bucket when it does not exist."""
        from src.infrastructure.storage.minio_store import MinIOStore

        mock_client = MagicMock()
        mock_minio_cls.return_value = mock_client
        mock_client.bucket_exists.return_value = False

        store = MinIOStore("localhost:9000", "key", "secret")
        result = store.upload("mybucket", "obj.pdf", "/tmp/file.pdf")

        assert result == "mybucket/obj.pdf"
        mock_client.make_bucket.assert_called_once_with("mybucket")
        mock_client.fput_object.assert_called_once_with(
            "mybucket", "obj.pdf", "/tmp/file.pdf"
        )

    @patch("src.infrastructure.storage.minio_store.Minio")
    def test_upload_skips_bucket_creation_if_exists(self, mock_minio_cls):
        """Upload does not create bucket when it already exists."""
        from src.infrastructure.storage.minio_store import MinIOStore

        mock_client = MagicMock()
        mock_minio_cls.return_value = mock_client
        mock_client.bucket_exists.return_value = True

        store = MinIOStore("localhost:9000", "key", "secret")
        store.upload("mybucket", "obj.pdf", "/tmp/file.pdf")

        mock_client.make_bucket.assert_not_called()

    @patch("src.infrastructure.storage.minio_store.Minio")
    def test_download(self, mock_minio_cls):
        """Download delegates to fget_object and returns dest path."""
        from src.infrastructure.storage.minio_store import MinIOStore

        mock_client = MagicMock()
        mock_minio_cls.return_value = mock_client

        store = MinIOStore("localhost:9000", "key", "secret")
        result = store.download("mybucket", "obj.pdf", "/tmp/dest.pdf")

        assert result == "/tmp/dest.pdf"
        mock_client.fget_object.assert_called_once_with(
            "mybucket", "obj.pdf", "/tmp/dest.pdf"
        )

    @patch("src.infrastructure.storage.minio_store.Minio")
    def test_exists_true(self, mock_minio_cls):
        """exists returns True when stat_object succeeds."""
        from src.infrastructure.storage.minio_store import MinIOStore

        mock_client = MagicMock()
        mock_minio_cls.return_value = mock_client

        store = MinIOStore("localhost:9000", "key", "secret")
        assert store.exists("mybucket", "obj.pdf") is True
        mock_client.stat_object.assert_called_once()

    @patch("src.infrastructure.storage.minio_store.Minio")
    def test_exists_false(self, mock_minio_cls):
        """exists returns False when stat_object raises an exception."""
        from src.infrastructure.storage.minio_store import MinIOStore

        mock_client = MagicMock()
        mock_minio_cls.return_value = mock_client
        mock_client.stat_object.side_effect = Exception("not found")

        store = MinIOStore("localhost:9000", "key", "secret")
        assert store.exists("mybucket", "missing.pdf") is False


# ── PostgresRegistry ────────────────────────────────────────────────────


class TestPostgresRegistry:
    """Tests for the PostgreSQL document registry adapter."""

    @patch("src.infrastructure.db.postgres_registry.psycopg2")
    def test_register(self, mock_psycopg2):
        """register inserts a document record."""
        from src.infrastructure.db.postgres_registry import PostgresRegistry
        from src.domain.models.source_document import SourceDocument

        mock_conn = MagicMock()
        mock_psycopg2.connect.return_value = mock_conn
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value.__enter__ = lambda s: mock_cursor
        mock_conn.cursor.return_value.__exit__ = MagicMock(return_value=False)

        registry = PostgresRegistry("postgresql://test")
        doc = SourceDocument(
            document_id="doc-1",
            source_filename="test.pdf",
            title_year=2024,
            title_number=1,
            object_store_path="bucket/test.pdf",
        )
        registry.register(doc)

        mock_cursor.execute.assert_called_once()
        mock_conn.commit.assert_called_once()
        mock_conn.close.assert_called_once()

    @patch("src.infrastructure.db.postgres_registry.psycopg2")
    def test_update_status(self, mock_psycopg2):
        """update_status executes an UPDATE query."""
        from src.infrastructure.db.postgres_registry import PostgresRegistry

        mock_conn = MagicMock()
        mock_psycopg2.connect.return_value = mock_conn
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value.__enter__ = lambda s: mock_cursor
        mock_conn.cursor.return_value.__exit__ = MagicMock(return_value=False)

        registry = PostgresRegistry("postgresql://test")
        registry.update_status("doc-1", "completed")

        mock_cursor.execute.assert_called_once()
        args = mock_cursor.execute.call_args[0]
        assert "UPDATE" in args[0]
        assert args[1] == ("completed", "doc-1")
        mock_conn.commit.assert_called_once()
        mock_conn.close.assert_called_once()

    @patch("src.infrastructure.db.postgres_registry.psycopg2")
    def test_get_found(self, mock_psycopg2):
        """get returns SourceDocument when row is found."""
        from datetime import datetime

        from src.infrastructure.db.postgres_registry import PostgresRegistry

        mock_conn = MagicMock()
        mock_psycopg2.connect.return_value = mock_conn
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value.__enter__ = lambda s: mock_cursor
        mock_conn.cursor.return_value.__exit__ = MagicMock(return_value=False)
        mock_cursor.fetchone.return_value = {
            "document_id": "doc-1",
            "source_filename": "test.pdf",
            "title_year": 2024,
            "title_number": 1,
            "object_store_path": "bucket/test.pdf",
            "status": "completed",
            "created_at": datetime(2024, 1, 1),
        }

        registry = PostgresRegistry("postgresql://test")
        result = registry.get("doc-1")

        assert result is not None
        assert result.document_id == "doc-1"
        assert result.status == "completed"
        mock_conn.close.assert_called_once()

    @patch("src.infrastructure.db.postgres_registry.psycopg2")
    def test_get_not_found(self, mock_psycopg2):
        """get returns None when no row is found."""
        from src.infrastructure.db.postgres_registry import PostgresRegistry

        mock_conn = MagicMock()
        mock_psycopg2.connect.return_value = mock_conn
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value.__enter__ = lambda s: mock_cursor
        mock_conn.cursor.return_value.__exit__ = MagicMock(return_value=False)
        mock_cursor.fetchone.return_value = None

        registry = PostgresRegistry("postgresql://test")
        result = registry.get("missing-doc")

        assert result is None
        mock_conn.close.assert_called_once()


# ── PyMuPDFExtractor ────────────────────────────────────────────────────


class TestPyMuPDFExtractor:
    """Tests for the PyMuPDF text extractor adapter."""

    @patch("src.infrastructure.extraction.pymupdf_extractor.fitz")
    def test_extract_pages(self, mock_fitz):
        """Extracts text from each page."""
        from src.infrastructure.extraction.pymupdf_extractor import PyMuPDFExtractor

        mock_doc = MagicMock()
        mock_fitz.open.return_value = mock_doc
        mock_doc.__len__ = lambda s: 2

        page1 = MagicMock()
        page1.get_text.return_value = "Page 1 text."
        page2 = MagicMock()
        page2.get_text.return_value = "Page 2 text."
        mock_doc.__getitem__ = lambda s, i: [page1, page2][i]

        extractor = PyMuPDFExtractor()
        result = extractor.extract_pages("/tmp/test.pdf")

        assert len(result) == 2
        assert result[0].page_number == 1
        assert result[0].text == "Page 1 text."
        assert result[1].page_number == 2
        mock_doc.close.assert_called_once()

    @patch("src.infrastructure.extraction.pymupdf_extractor.fitz")
    def test_layout_extraction_fallback(self, mock_fitz):
        """Falls back to basic get_text when layout mode fails."""
        from src.infrastructure.extraction.pymupdf_extractor import PyMuPDFExtractor

        mock_doc = MagicMock()
        mock_fitz.open.return_value = mock_doc
        mock_doc.__len__ = lambda s: 1

        page = MagicMock()
        page.get_text.side_effect = [
            Exception("layout unavailable"),
            "Fallback text.",
        ]
        mock_doc.__getitem__ = lambda s, i: page

        extractor = PyMuPDFExtractor()
        result = extractor.extract_pages("/tmp/test.pdf")

        assert len(result) == 1
        assert result[0].text == "Fallback text."


# ── FallbackPyPDFExtractor ──────────────────────────────────────────────


class TestFallbackPyPDFExtractor:
    """Tests for the pypdf fallback extractor adapter."""

    @patch("src.infrastructure.extraction.fallback_pypdf_extractor.PdfReader")
    def test_extract_pages(self, mock_reader_cls):
        """Extracts text from each page using pypdf."""
        from src.infrastructure.extraction.fallback_pypdf_extractor import (
            FallbackPyPDFExtractor,
        )

        mock_reader = MagicMock()
        mock_reader_cls.return_value = mock_reader

        page1 = MagicMock()
        page1.extract_text.return_value = "Page 1."
        page2 = MagicMock()
        page2.extract_text.return_value = None  # returns None
        mock_reader.pages = [page1, page2]

        extractor = FallbackPyPDFExtractor()
        result = extractor.extract_pages("/tmp/test.pdf")

        assert len(result) == 2
        assert result[0].text == "Page 1."
        assert result[0].page_number == 1
        assert result[1].text == ""  # None becomes ""
        assert result[1].page_number == 2
