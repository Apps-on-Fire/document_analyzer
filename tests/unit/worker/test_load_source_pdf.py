"""Tests for the load_source_pdf service."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from src.application.services.load_source_pdf import load_from_local, load_from_store


class TestLoadFromLocal:
    """Tests for load_from_local."""

    @patch("src.application.services.load_source_pdf.os.path.isfile", return_value=True)
    def test_file_exists(self, mock_isfile):
        """Returns the path when the file exists."""
        result = load_from_local("/tmp/test.pdf")
        assert result == "/tmp/test.pdf"
        mock_isfile.assert_called_once_with("/tmp/test.pdf")

    @patch(
        "src.application.services.load_source_pdf.os.path.isfile", return_value=False
    )
    def test_file_not_found(self, mock_isfile):
        """Raises FileNotFoundError when path does not exist."""
        with pytest.raises(FileNotFoundError, match="PDF not found"):
            load_from_local("/nonexistent/file.pdf")


class TestLoadFromStore:
    """Tests for load_from_store."""

    @patch("src.application.services.load_source_pdf.tempfile")
    def test_downloads_from_store(self, mock_tempfile, mock_object_store):
        """Downloads from object store and returns temp file path."""
        mock_file = MagicMock()
        mock_file.name = "/tmp/tmpXXXXXX.pdf"
        mock_tempfile.NamedTemporaryFile.return_value = mock_file
        mock_object_store.exists.return_value = True

        result = load_from_store("bucket", "key.pdf", mock_object_store)
        assert result == "/tmp/tmpXXXXXX.pdf"
        mock_object_store.download.assert_called_once_with(
            "bucket", "key.pdf", "/tmp/tmpXXXXXX.pdf"
        )

    def test_object_not_found(self, mock_object_store):
        """Raises FileNotFoundError when object does not exist."""
        mock_object_store.exists.return_value = False
        with pytest.raises(FileNotFoundError, match="not found in store"):
            load_from_store("bucket", "missing.pdf", mock_object_store)
