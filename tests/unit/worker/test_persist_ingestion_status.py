"""Tests for the persist_ingestion_status service."""

from __future__ import annotations

from src.application.services.persist_ingestion_status import (
    mark_completed,
    mark_failed,
    mark_processing,
)


class TestMarkProcessing:
    """Tests for mark_processing."""

    def test_updates_status(self, mock_registry):
        """Calls registry.update_status with 'processing'."""
        mark_processing("doc-1", mock_registry)
        mock_registry.update_status.assert_called_once_with("doc-1", "processing")


class TestMarkCompleted:
    """Tests for mark_completed."""

    def test_updates_status(self, mock_registry):
        """Calls registry.update_status with 'completed'."""
        mark_completed("doc-1", mock_registry)
        mock_registry.update_status.assert_called_once_with("doc-1", "completed")


class TestMarkFailed:
    """Tests for mark_failed."""

    def test_updates_status(self, mock_registry):
        """Calls registry.update_status with 'failed'."""
        mark_failed("doc-1", mock_registry, reason="timeout")
        mock_registry.update_status.assert_called_once_with("doc-1", "failed")

    def test_default_reason(self, mock_registry):
        """Works without specifying a reason."""
        mark_failed("doc-1", mock_registry)
        mock_registry.update_status.assert_called_once_with("doc-1", "failed")
