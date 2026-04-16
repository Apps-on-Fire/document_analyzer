"""Service for updating ingestion job status in the document registry."""

from __future__ import annotations

import logging

from src.domain.ports.document_registry import DocumentRegistry

logger = logging.getLogger(__name__)


def mark_processing(document_id: str, registry: DocumentRegistry) -> None:
    """Mark a document as currently being processed.

    Args:
        document_id: Identifier of the document.
        registry: A DocumentRegistry port implementation.
    """
    registry.update_status(document_id, "processing")
    logger.info("Document %s marked as processing", document_id)


def mark_completed(document_id: str, registry: DocumentRegistry) -> None:
    """Mark a document as successfully ingested.

    Args:
        document_id: Identifier of the document.
        registry: A DocumentRegistry port implementation.
    """
    registry.update_status(document_id, "completed")
    logger.info("Document %s marked as completed", document_id)


def mark_failed(document_id: str, registry: DocumentRegistry, reason: str = "") -> None:
    """Mark a document as failed.

    Args:
        document_id: Identifier of the document.
        registry: A DocumentRegistry port implementation.
        reason: Optional failure reason for logging.
    """
    registry.update_status(document_id, "failed")
    logger.error("Document %s marked as failed: %s", document_id, reason or "unknown")
