"""Document listing endpoint.

Returns the list of all documents with their current ingestion status,
fetched live from PostgreSQL.
"""

import logging
import os
from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel

from src.infrastructure.db.postgres import list_documents

router = APIRouter(prefix="/api/v1", tags=["documents"])

logger = logging.getLogger(__name__)


class DocumentInfo(BaseModel):
    """A single document's status information."""

    document_id: str
    source_filename: str | None
    title_year: int | None
    title_number: int | None
    status: str
    error_message: str | None
    created_at: str
    updated_at: str


class DocumentsListResponse(BaseModel):
    """Response containing all documents and their statuses."""

    documents: list[DocumentInfo]
    total: int


def _get_dsn() -> str:
    """Read the PostgreSQL DSN from environment."""
    return os.environ.get(
        "POSTGRES_DSN",
        "postgresql://nextlex:nextlex@localhost:5434/nextlex",
    )


def _format_timestamp(timestamp: datetime | str | None) -> str:
    """Convert a timestamp to ISO string."""
    if timestamp is None:
        return ""
    if isinstance(timestamp, datetime):
        return timestamp.isoformat()
    return str(timestamp)


@router.get("/documents", response_model=DocumentsListResponse)
def get_documents() -> DocumentsListResponse:
    """List all documents with their current ingestion status.

    Returns:
        A list of documents with status, title number, and timestamps.
    """
    rows = list_documents(_get_dsn())

    documents = [
        DocumentInfo(
            document_id=row.get("document_id", ""),
            source_filename=row.get("source_filename"),
            title_year=row.get("title_year"),
            title_number=row.get("title_number"),
            status=row.get("status", "unknown"),
            error_message=row.get("error_message"),
            created_at=_format_timestamp(row.get("created_at")),
            updated_at=_format_timestamp(row.get("updated_at")),
        )
        for row in rows
    ]

    return DocumentsListResponse(documents=documents, total=len(documents))
