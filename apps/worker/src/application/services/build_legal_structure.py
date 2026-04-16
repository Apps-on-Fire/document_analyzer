"""Service that builds a LegalNode tree from normalised page blocks."""

from __future__ import annotations

import logging

from src.domain.models.legal_node import LegalNode
from src.domain.ports.text_extractor import PageBlock
from src.infrastructure.parsing.legal_structure_parser import parse

logger = logging.getLogger(__name__)


def build_legal_structure(pages: list[PageBlock], document_id: str) -> LegalNode:
    """Parse normalised page blocks into a legal document tree.

    Args:
        pages: Normalised page blocks (headers stripped, text cleaned).
        document_id: Identifier for the source document.

    Returns:
        Root LegalNode of the parsed tree.
    """
    root = parse(pages, document_id)
    logger.info(
        "Built legal structure for %s: %d top-level children",
        document_id,
        len(root.children),
    )
    return root
