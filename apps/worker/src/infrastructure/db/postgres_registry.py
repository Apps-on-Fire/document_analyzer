"""DocumentRegistry implementation backed by PostgreSQL."""

from __future__ import annotations

import logging

import psycopg2
from psycopg2.extras import RealDictCursor

from src.domain.models.source_document import SourceDocument
from src.domain.ports.document_registry import DocumentRegistry

logger = logging.getLogger(__name__)


class PostgresRegistry(DocumentRegistry):
    """Manage document metadata in PostgreSQL."""

    def __init__(self, dsn: str) -> None:
        """Initialise with a PostgreSQL connection string.

        Args:
            dsn: PostgreSQL DSN (e.g. ``postgresql://user:pass@host/db``).
        """
        self._dsn = dsn

    def _connect(self) -> psycopg2.extensions.connection:
        """Open a new database connection."""
        return psycopg2.connect(self._dsn)

    def register(self, document: SourceDocument) -> None:
        """Insert a new document record.

        Args:
            document: The document metadata to persist.
        """
        sql = """
            INSERT INTO source_documents
                (document_id, source_filename, title_year, title_number,
                 object_store_path, status, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (document_id) DO UPDATE SET
                status = EXCLUDED.status
        """
        conn = self._connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    sql,
                    (
                        document.document_id,
                        document.source_filename,
                        document.title_year,
                        document.title_number,
                        document.object_store_path,
                        document.status,
                        document.created_at,
                    ),
                )
            conn.commit()
            logger.info("Registered document %s", document.document_id)
        finally:
            conn.close()

    def update_status(self, document_id: str, status: str) -> None:
        """Update the ingestion status of a document.

        Args:
            document_id: Identifier of the document.
            status: New status value.
        """
        sql = "UPDATE source_documents SET status = %s WHERE document_id = %s"
        conn = self._connect()
        try:
            with conn.cursor() as cur:
                cur.execute(sql, (status, document_id))
            conn.commit()
            logger.info("Updated document %s status to %s", document_id, status)
        finally:
            conn.close()

    def get(self, document_id: str) -> SourceDocument | None:
        """Retrieve a document by its identifier.

        Args:
            document_id: Identifier of the document.

        Returns:
            The SourceDocument if found, None otherwise.
        """
        sql = "SELECT * FROM source_documents WHERE document_id = %s"
        conn = self._connect()
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(sql, (document_id,))
                row = cur.fetchone()
            if row is None:
                return None
            return SourceDocument(
                document_id=row["document_id"],
                source_filename=row["source_filename"],
                title_year=row["title_year"],
                title_number=row["title_number"],
                object_store_path=row["object_store_path"],
                status=row["status"],
                created_at=row["created_at"],
            )
        finally:
            conn.close()
