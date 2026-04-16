"""NextLex shared library — common models, configuration, and utilities."""

from nextlex_shared.config import Settings, get_settings
from nextlex_shared.enums import AnswerStatus, HeadingLevel, IngestionStatus
from nextlex_shared.ids import (
    build_chunk_id,
    build_citation_label,
    build_document_id,
    build_section_id,
)
from nextlex_shared.logging import configure_logging, get_logger
from nextlex_shared.schemas import (
    AnswerResponse,
    ChunkMetadata,
    EvidenceChunk,
    FeedbackRequest,
    QueryRequest,
)

__all__ = [
    # config
    "Settings",
    "get_settings",
    # enums
    "AnswerStatus",
    "HeadingLevel",
    "IngestionStatus",
    # ids
    "build_chunk_id",
    "build_citation_label",
    "build_document_id",
    "build_section_id",
    # logging
    "configure_logging",
    "get_logger",
    # schemas
    "AnswerResponse",
    "ChunkMetadata",
    "EvidenceChunk",
    "FeedbackRequest",
    "QueryRequest",
]
