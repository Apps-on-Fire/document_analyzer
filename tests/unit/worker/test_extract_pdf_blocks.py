"""Tests for the extract_pdf_blocks service."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from src.domain.ports.text_extractor import PageBlock
from src.application.services.extract_pdf_blocks import extract_pdf_blocks


class TestExtractPdfBlocks:
    """Tests for extract_pdf_blocks with mocked extractors."""

    @patch("src.application.services.extract_pdf_blocks.PyMuPDFExtractor")
    def test_primary_extractor_succeeds(self, mock_pymupdf_cls):
        """When PyMuPDF works, its result is returned."""
        mock_instance = MagicMock()
        mock_instance.extract_pages.return_value = [
            PageBlock(page_number=1, text="Page one."),
        ]
        mock_pymupdf_cls.return_value = mock_instance

        result = extract_pdf_blocks("/fake/path.pdf")
        assert len(result) == 1
        assert result[0].text == "Page one."
        mock_instance.extract_pages.assert_called_once_with("/fake/path.pdf")

    @patch("src.application.services.extract_pdf_blocks.FallbackPyPDFExtractor")
    @patch("src.application.services.extract_pdf_blocks.PyMuPDFExtractor")
    def test_fallback_on_primary_failure(self, mock_pymupdf_cls, mock_pypdf_cls):
        """When PyMuPDF fails, pypdf fallback is used."""
        mock_pymupdf = MagicMock()
        mock_pymupdf.extract_pages.side_effect = RuntimeError("fitz broken")
        mock_pymupdf_cls.return_value = mock_pymupdf

        mock_pypdf = MagicMock()
        mock_pypdf.extract_pages.return_value = [
            PageBlock(page_number=1, text="Fallback page."),
        ]
        mock_pypdf_cls.return_value = mock_pypdf

        result = extract_pdf_blocks("/fake/path.pdf")
        assert len(result) == 1
        assert result[0].text == "Fallback page."

    @patch("src.application.services.extract_pdf_blocks.FallbackPyPDFExtractor")
    @patch("src.application.services.extract_pdf_blocks.PyMuPDFExtractor")
    def test_both_fail_raises_runtime_error(self, mock_pymupdf_cls, mock_pypdf_cls):
        """When both extractors fail, RuntimeError is raised."""
        mock_pymupdf = MagicMock()
        mock_pymupdf.extract_pages.side_effect = RuntimeError("fitz broken")
        mock_pymupdf_cls.return_value = mock_pymupdf

        mock_pypdf = MagicMock()
        mock_pypdf.extract_pages.side_effect = RuntimeError("pypdf broken")
        mock_pypdf_cls.return_value = mock_pypdf

        with pytest.raises(RuntimeError, match="Both extractors failed"):
            extract_pdf_blocks("/fake/path.pdf")
