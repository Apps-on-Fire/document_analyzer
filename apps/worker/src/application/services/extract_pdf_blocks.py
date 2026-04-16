"""Service for extracting page blocks from a PDF file.

Tries PyMuPDF first and falls back to pypdf on failure.
"""

from __future__ import annotations

import logging

from src.domain.ports.text_extractor import PageBlock
from src.infrastructure.extraction.fallback_pypdf_extractor import (
    FallbackPyPDFExtractor,
)
from src.infrastructure.extraction.pymupdf_extractor import PyMuPDFExtractor

logger = logging.getLogger(__name__)


def extract_pdf_blocks(pdf_path: str) -> list[PageBlock]:
    """Extract page blocks from a PDF, with automatic fallback.

    Attempts extraction with PyMuPDF first.  If that fails, retries
    with pypdf as a fallback.

    Args:
        pdf_path: Filesystem path to the PDF file.

    Returns:
        List of PageBlock instances extracted from the PDF.

    Raises:
        RuntimeError: If both extractors fail.
    """
    try:
        extractor = PyMuPDFExtractor()
        pages = extractor.extract_pages(pdf_path)
        logger.info("Extracted %d pages with PyMuPDF", len(pages))
        return pages
    except Exception:
        logger.warning(
            "PyMuPDF extraction failed for %s, falling back to pypdf",
            pdf_path,
            exc_info=True,
        )

    try:
        fallback = FallbackPyPDFExtractor()
        pages = fallback.extract_pages(pdf_path)
        logger.info("Extracted %d pages with pypdf fallback", len(pages))
        return pages
    except Exception as exc:
        raise RuntimeError(f"Both extractors failed for {pdf_path}") from exc
