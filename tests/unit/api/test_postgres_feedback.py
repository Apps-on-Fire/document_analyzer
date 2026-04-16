"""Tests for the PostgreSQL feedback store infrastructure adapter."""

from unittest.mock import MagicMock, patch

import pytest

from src.infrastructure.db.postgres import (
    PostgresFeedbackStore,
    ensure_feedback_table,
    get_connection,
)


class TestGetConnection:
    """Tests for the get_connection context manager."""

    @patch("src.infrastructure.db.postgres.psycopg2.connect")
    def test_yields_connection_and_closes(self, mock_connect):
        """Connection is yielded and closed on exit."""
        mock_conn = MagicMock()
        mock_connect.return_value = mock_conn

        with get_connection("postgresql://test") as conn:
            assert conn is mock_conn

        mock_connect.assert_called_once_with("postgresql://test")
        mock_conn.close.assert_called_once()

    @patch("src.infrastructure.db.postgres.psycopg2.connect")
    def test_closes_on_exception(self, mock_connect):
        """Connection is closed even when the body raises."""
        mock_conn = MagicMock()
        mock_connect.return_value = mock_conn

        with pytest.raises(RuntimeError):
            with get_connection("postgresql://test") as conn:
                raise RuntimeError("boom")

        mock_conn.close.assert_called_once()


class TestEnsureFeedbackTable:
    """Tests for feedback table creation."""

    @patch("src.infrastructure.db.postgres.psycopg2.connect")
    def test_creates_table(self, mock_connect):
        """ensure_feedback_table executes CREATE TABLE and commits."""
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value.__enter__ = lambda self: mock_cursor
        mock_conn.cursor.return_value.__exit__ = MagicMock(return_value=False)
        mock_connect.return_value = mock_conn

        ensure_feedback_table("postgresql://test")

        mock_cursor.execute.assert_called_once()
        executed_sql = mock_cursor.execute.call_args[0][0]
        assert "CREATE TABLE IF NOT EXISTS feedback" in executed_sql
        mock_conn.commit.assert_called_once()


class TestPostgresFeedbackStore:
    """Tests for the PostgresFeedbackStore class."""

    @patch("src.infrastructure.db.postgres.psycopg2.connect")
    def test_save_feedback_success(self, mock_connect):
        """Successful insert returns True."""
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value.__enter__ = lambda self: mock_cursor
        mock_conn.cursor.return_value.__exit__ = MagicMock(return_value=False)
        mock_connect.return_value = mock_conn

        store = PostgresFeedbackStore(dsn="postgresql://test")
        result = store.save_feedback(
            query_id="q-1",
            question="What?",
            answer_status="success",
            is_useful=True,
            is_grounded=True,
            comment="Good",
        )

        assert result is True
        mock_cursor.execute.assert_called_once()
        mock_conn.commit.assert_called_once()

    @patch("src.infrastructure.db.postgres.psycopg2.connect")
    def test_save_feedback_exception_returns_false(self, mock_connect):
        """Database error during save returns False."""
        import psycopg2

        mock_connect.side_effect = psycopg2.Error("connection failed")

        store = PostgresFeedbackStore(dsn="postgresql://test")
        result = store.save_feedback(
            query_id="q-1",
            question="What?",
            answer_status="success",
            is_useful=True,
            is_grounded=True,
            comment="",
        )

        assert result is False

    @patch("src.infrastructure.db.postgres.psycopg2.connect")
    def test_save_feedback_passes_correct_params(self, mock_connect):
        """The INSERT statement receives the correct parameter tuple."""
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value.__enter__ = lambda self: mock_cursor
        mock_conn.cursor.return_value.__exit__ = MagicMock(return_value=False)
        mock_connect.return_value = mock_conn

        store = PostgresFeedbackStore(dsn="postgresql://test")
        store.save_feedback(
            query_id="q-99",
            question="Test question",
            answer_status="error",
            is_useful=False,
            is_grounded=False,
            comment="Bad",
        )

        insert_params = mock_cursor.execute.call_args[0][1]
        assert insert_params == (
            "q-99",
            "Test question",
            "error",
            False,
            False,
            "Bad",
        )
