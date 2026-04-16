"""Domain model representing a source PDF document for ingestion."""

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class SourceDocument:
    """A source legal document (PDF) tracked for ingestion."""

    document_id: str
    source_filename: str
    title_year: int
    title_number: int
    object_store_path: str
    status: str = "pending"
    created_at: datetime = field(default_factory=datetime.utcnow)
