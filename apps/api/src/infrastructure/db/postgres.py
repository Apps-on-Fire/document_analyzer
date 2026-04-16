"""PostgreSQL connection helpers and feedback storage.

Implements the FeedbackStore port using psycopg2 for direct SQL access.
"""

import logging
from contextlib import contextmanager
from typing import Generator

import psycopg2
from psycopg2.extensions import connection as PgConnection

from src.domain.ports.feedback_store import FeedbackStore

logger = logging.getLogger(__name__)

_CREATE_FEEDBACK_TABLE = """
CREATE TABLE IF NOT EXISTS feedback (
    id SERIAL PRIMARY KEY,
    query_id VARCHAR(64) NOT NULL,
    question TEXT NOT NULL,
    answer_status VARCHAR(32) NOT NULL,
    is_useful BOOLEAN NOT NULL,
    is_grounded BOOLEAN NOT NULL,
    comment TEXT DEFAULT '',
    created_at TIMESTAMP DEFAULT NOW()
);
"""

_INSERT_FEEDBACK = """
INSERT INTO feedback (query_id, question, answer_status, is_useful, is_grounded, comment)
VALUES (%s, %s, %s, %s, %s, %s);
"""


@contextmanager
def get_connection(dsn: str) -> Generator[PgConnection, None, None]:
    """Open a PostgreSQL connection and ensure it is closed on exit.

    Args:
        dsn: The PostgreSQL connection string.

    Yields:
        An open psycopg2 connection.
    """
    conn = psycopg2.connect(dsn)
    try:
        yield conn
    finally:
        conn.close()


def ensure_feedback_table(dsn: str) -> None:
    """Create the feedback table if it does not already exist.

    Args:
        dsn: The PostgreSQL connection string.
    """
    with get_connection(dsn) as conn:
        with conn.cursor() as cur:
            cur.execute(_CREATE_FEEDBACK_TABLE)
        conn.commit()
    logger.info("Ensured feedback table exists")


_CREATE_DOCUMENTS_TABLE = """
CREATE TABLE IF NOT EXISTS documents (
    id SERIAL PRIMARY KEY,
    document_id TEXT UNIQUE NOT NULL,
    source_filename TEXT,
    title_year INTEGER,
    title_number INTEGER,
    status TEXT NOT NULL DEFAULT 'pending',
    error_message TEXT,
    object_store_path TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
"""

_ADD_ERROR_MESSAGE_COLUMN = """
ALTER TABLE documents ADD COLUMN IF NOT EXISTS error_message TEXT;
"""

_INSERT_DOCUMENT = """
INSERT INTO documents (document_id, source_filename, title_year, title_number, status)
VALUES (%s, %s, %s, %s, %s)
ON CONFLICT (document_id) DO UPDATE
SET status = EXCLUDED.status, updated_at = now();
"""

_UPDATE_DOCUMENT_STATUS = """
UPDATE documents SET status = %s, error_message = %s, updated_at = now()
WHERE document_id = %s;
"""

_SELECT_ALL_DOCUMENTS = """
SELECT document_id, source_filename, title_year, title_number, status,
       error_message, created_at, updated_at
FROM documents ORDER BY created_at DESC;
"""


def ensure_documents_table(dsn: str) -> None:
    """Create the documents table if it does not already exist.

    Also adds the error_message column if upgrading from an older schema.

    Args:
        dsn: The PostgreSQL connection string.
    """
    with get_connection(dsn) as conn:
        with conn.cursor() as cur:
            cur.execute(_CREATE_DOCUMENTS_TABLE)
            cur.execute(_ADD_ERROR_MESSAGE_COLUMN)
        conn.commit()
    logger.info("Ensured documents table exists")


def register_document(
    dsn: str,
    document_id: str,
    source_filename: str,
    title_year: int,
    title_number: int,
    status: str = "processing",
) -> None:
    """Insert or update a document record.

    Args:
        dsn: PostgreSQL connection string.
        document_id: Unique identifier for the document.
        source_filename: Original filename.
        title_year: CFR title year.
        title_number: CFR title number.
        status: Current ingestion status.
    """
    with get_connection(dsn) as conn:
        with conn.cursor() as cur:
            cur.execute(
                _INSERT_DOCUMENT,
                (document_id, source_filename, title_year, title_number, status),
            )
        conn.commit()


def update_document_status(
    dsn: str,
    document_id: str,
    status: str,
    error_message: str | None = None,
) -> None:
    """Update the status and optional error message of a document.

    Args:
        dsn: PostgreSQL connection string.
        document_id: The document to update.
        status: New status value.
        error_message: Optional error description when status is 'failed'.
    """
    with get_connection(dsn) as conn:
        with conn.cursor() as cur:
            cur.execute(_UPDATE_DOCUMENT_STATUS, (status, error_message, document_id))
        conn.commit()


def list_documents(dsn: str) -> list[dict]:
    """List all documents with their current status.

    Args:
        dsn: PostgreSQL connection string.

    Returns:
        A list of document dicts with id, filename, title, status, timestamps.
    """
    with get_connection(dsn) as conn:
        with conn.cursor() as cur:
            cur.execute(_SELECT_ALL_DOCUMENTS)
            columns = [desc[0] for desc in cur.description]
            rows = cur.fetchall()
    return [dict(zip(columns, row)) for row in rows]


class PostgresFeedbackStore(FeedbackStore):
    """Feedback store backed by a PostgreSQL database.

    Args:
        dsn: PostgreSQL connection string.
    """

    def __init__(self, dsn: str) -> None:
        self._dsn = dsn

    def save_feedback(
        self,
        query_id: str,
        question: str,
        answer_status: str,
        is_useful: bool,
        is_grounded: bool,
        comment: str,
    ) -> bool:
        """Persist a feedback record to PostgreSQL.

        Args:
            query_id: The query this feedback relates to.
            question: The original question text.
            answer_status: The answer status that was returned.
            is_useful: Whether the user found the answer useful.
            is_grounded: Whether the user considers the answer grounded.
            comment: Free-text comment from the user.

        Returns:
            True if the feedback was saved successfully, False otherwise.
        """
        try:
            with get_connection(self._dsn) as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        _INSERT_FEEDBACK,
                        (
                            query_id,
                            question,
                            answer_status,
                            is_useful,
                            is_grounded,
                            comment,
                        ),
                    )
                conn.commit()
            logger.info("Saved feedback for query %s", query_id)
            return True
        except psycopg2.Error as exc:
            logger.error(
                "Failed to save feedback for query %s: %s",
                query_id,
                exc,
            )
            return False
