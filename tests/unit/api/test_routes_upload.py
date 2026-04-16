"""Tests for the document upload endpoint."""

from io import BytesIO
from unittest.mock import patch

from fastapi.testclient import TestClient

from src.main import app

client = TestClient(app)

_MOCK_PATCHES = [
    "src.api.routes.upload._register_document",
    "src.api.routes.upload._run_ingestion_subprocess",
]


class TestUploadEndpoint:
    """Tests for POST /api/v1/upload."""

    @patch("src.api.routes.upload._title_number_exists", return_value=False)
    @patch(*_MOCK_PATCHES[:1])
    @patch(*_MOCK_PATCHES[1:])
    def test_upload_pdf_accepted(self, mock_ingest, mock_register, mock_exists):
        """Uploading a valid PDF with unique title returns success."""
        response = client.post(
            "/api/v1/upload",
            files={"file": ("test.pdf", BytesIO(b"%PDF-1.4 fake"), "application/pdf")},
            data={"title_number": "5"},
        )

        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "processing"
        assert body["filename"] == "test.pdf"
        assert body["title_number"] == 5
        assert len(body["document_id"]) == 36

    def test_upload_non_pdf_rejected(self):
        """Uploading a non-PDF file returns 400."""
        response = client.post(
            "/api/v1/upload",
            files={"file": ("test.txt", BytesIO(b"not a pdf"), "text/plain")},
            data={"title_number": "1"},
        )

        assert response.status_code == 400
        assert "PDF" in response.json()["detail"]

    def test_upload_missing_title_number(self):
        """Missing title_number returns 422 validation error."""
        response = client.post(
            "/api/v1/upload",
            files={"file": ("doc.pdf", BytesIO(b"%PDF"), "application/pdf")},
        )

        assert response.status_code == 422

    @patch("src.api.routes.upload._title_number_exists", return_value=False)
    def test_upload_zero_title_rejected(self, mock_exists):
        """Title number 0 is rejected."""
        response = client.post(
            "/api/v1/upload",
            files={"file": ("doc.pdf", BytesIO(b"%PDF"), "application/pdf")},
            data={"title_number": "0"},
        )

        assert response.status_code == 400
        assert "positive" in response.json()["detail"]

    @patch("src.api.routes.upload._title_number_exists", return_value=True)
    def test_upload_duplicate_title_returns_409(self, mock_exists):
        """Duplicate title_number returns 409 conflict."""
        response = client.post(
            "/api/v1/upload",
            files={"file": ("doc.pdf", BytesIO(b"%PDF"), "application/pdf")},
            data={"title_number": "1"},
        )

        assert response.status_code == 409
        body = response.json()
        assert "already exists" in body["detail"]
        assert "unique" in body["detail"]

    @patch("src.api.routes.upload._title_number_exists", return_value=False)
    @patch("src.api.routes.upload._register_document")
    @patch("src.api.routes.upload._run_ingestion_subprocess")
    def test_upload_response_has_title_number(
        self, mock_ingest, mock_register, mock_exists
    ):
        """Response includes the title_number that was assigned."""
        response = client.post(
            "/api/v1/upload",
            files={"file": ("doc.pdf", BytesIO(b"%PDF"), "application/pdf")},
            data={"title_number": "42"},
        )

        body = response.json()
        assert body["title_number"] == 42
        assert "Title 42" in body["message"]
