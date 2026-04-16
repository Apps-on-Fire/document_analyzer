"""TextExtractor implementation using PyMuPDF (fitz)."""

import logging

import fitz  # PyMuPDF

from src.domain.ports.text_extractor import PageBlock, TextExtractor

logger = logging.getLogger(__name__)


class PyMuPDFExtractor(TextExtractor):
    """Extract text from PDFs using PyMuPDF with layout-preserving extraction."""

    def extract_pages(self, pdf_path: str) -> list[PageBlock]:
        """Extract text page-by-page using PyMuPDF.

        Attempts layout-preserving extraction first, falling back to
        standard extraction if layout mode is unavailable.

        Args:
            pdf_path: Filesystem path to the PDF file.

        Returns:
            List of PageBlock instances, one per page.
        """
        pages: list[PageBlock] = []
        doc = fitz.open(pdf_path)
        try:
            for page_num in range(len(doc)):
                page = doc[page_num]
                try:
                    text = page.get_text("text", sort=True)
                except Exception:
                    logger.warning(
                        "Layout extraction failed on page %d, using fallback",
                        page_num + 1,
                    )
                    text = page.get_text()
                pages.append(PageBlock(page_number=page_num + 1, text=text))
        finally:
            doc.close()
        logger.info("PyMuPDF extracted %d pages from %s", len(pages), pdf_path)
        return pages
