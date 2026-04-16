"""Pydantic DTOs for query request/response serialisation.

Re-exports shared schemas so the API layer has a single import point.
"""

from pydantic import BaseModel


class QueryRequest(BaseModel):
    """Incoming question from the user."""

    question: str
    title_filter: int | None = None
    part_filter: str | None = None
    top_k: int = 10


class EvidenceChunkDTO(BaseModel):
    """Wire representation of a single evidence chunk."""

    chunk_id: str
    citation_label: str
    text: str
    parent_section_id: str
    score: float
    metadata: dict


class AnswerResponse(BaseModel):
    """Structured answer produced by the QA pipeline."""

    status: str
    answer_markdown: str
    citations: list[dict]
    limitations: list[str]
    reasoning_summary: str
    query_id: str
    evidence_chunks: list[EvidenceChunkDTO]


class FeedbackRequest(BaseModel):
    """User feedback on a previous answer."""

    query_id: str
    question: str
    answer_status: str
    is_useful: bool
    is_grounded: bool
    comment: str = ""


class FeedbackResponse(BaseModel):
    """Acknowledgement of stored feedback."""

    is_success: bool
    message: str
