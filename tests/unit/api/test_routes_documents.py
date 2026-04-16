"""Tests for the documents listing endpoint."""

from datetime import datetime, timezone
from unittest.mock import patch

from fastapi.testclient import TestClient

from src.main import app

client = TestClient(app)


class TestDocumentsEndpoint:
    """Tests for GET /api/v1/documents."""

    @patch("src.api.routes.documents.list_documents")
    def test_returns_documents_list(self, mock_list):
        """Returns a list of documents from PostgreSQL."""
        mock_list.return_value = [
            {
                "document_id": "doc-1",
                "source_filename": "test.pdf",
                "title_year": 2025,
                "title_number": 1,
                "status": "completed",
                "error_message": None,
                "created_at": datetime(2025, 1, 1, tzinfo=timezone.utc),
                "updated_at": datetime(2025, 1, 1, tzinfo=timezone.utc),
            },
        ]

        response = client.get("/api/v1/documents")

        assert response.status_code == 200
        body = response.json()
        assert body["total"] == 1
        assert body["documents"][0]["document_id"] == "doc-1"
        assert body["documents"][0]["title_number"] == 1
        assert body["documents"][0]["status"] == "completed"
        assert body["documents"][0]["error_message"] is None

    @patch("src.api.routes.documents.list_documents")
    def test_empty_list(self, mock_list):
        """Returns empty list when no documents exist."""
        mock_list.return_value = []

        response = client.get("/api/v1/documents")

        assert response.status_code == 200
        body = response.json()
        assert body["total"] == 0
        assert body["documents"] == []

    @patch("src.api.routes.documents.list_documents")
    def test_multiple_statuses(self, mock_list):
        """Documents with different statuses are returned."""
        mock_list.return_value = [
            {
                "document_id": "d-1",
                "source_filename": "a.pdf",
                "title_year": 2025,
                "title_number": 1,
                "status": "completed",
                "error_message": None,
                "created_at": "2025-01-01",
                "updated_at": "2025-01-01",
            },
            {
                "document_id": "d-2",
                "source_filename": "b.pdf",
                "title_year": 2025,
                "title_number": 3,
                "status": "processing",
                "error_message": None,
                "created_at": "2025-01-02",
                "updated_at": "2025-01-02",
            },
            {
                "document_id": "d-3",
                "source_filename": "c.pdf",
                "title_year": 2025,
                "title_number": 5,
                "status": "failed",
                "error_message": "Embedding generation failed",
                "created_at": "2025-01-03",
                "updated_at": "2025-01-03",
            },
        ]

        response = client.get("/api/v1/documents")

        body = response.json()
        assert body["total"] == 3
        statuses = [d["status"] for d in body["documents"]]
        assert "completed" in statuses
        assert "processing" in statuses
        assert "failed" in statuses

    @patch("src.api.routes.documents.list_documents")
    def test_response_includes_title_number(self, mock_list):
        """Each document includes its title_number."""
        mock_list.return_value = [
            {
                "document_id": "d-1",
                "source_filename": "x.pdf",
                "title_year": 2025,
                "title_number": 42,
                "status": "completed",
                "error_message": None,
                "created_at": None,
                "updated_at": None,
            },
        ]

        response = client.get("/api/v1/documents")

        body = response.json()
        assert body["documents"][0]["title_number"] == 42
