"""Port (abstract interface) for extracting text from PDF files."""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class PageBlock:
    """A single page of extracted text with metadata."""

    page_number: int
    text: str
    is_header: bool = False
    is_footer: bool = False


class TextExtractor(ABC):
    """Abstract interface for PDF text extraction."""

    @abstractmethod
    def extract_pages(self, pdf_path: str) -> list[PageBlock]:
        """Extract text from each page of the given PDF file.

        Args:
            pdf_path: Filesystem path to the PDF file.

        Returns:
            List of PageBlock instances, one per page.
        """
        ...
