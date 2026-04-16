"""TextExtractor implementation using pypdf as a fallback."""

import logging

from pypdf import PdfReader

from src.domain.ports.text_extractor import PageBlock, TextExtractor

logger = logging.getLogger(__name__)


class FallbackPyPDFExtractor(TextExtractor):
    """Fallback PDF text extractor using the pypdf library."""

    def extract_pages(self, pdf_path: str) -> list[PageBlock]:
        """Extract text page-by-page using pypdf.

        Args:
            pdf_path: Filesystem path to the PDF file.

        Returns:
            List of PageBlock instances, one per page.
        """
        pages: list[PageBlock] = []
        reader = PdfReader(pdf_path)
        for page_num, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            pages.append(PageBlock(page_number=page_num, text=text))
        logger.info("pypdf extracted %d pages from %s", len(pages), pdf_path)
        return pages
