"""Pydantic models shared across NextLex services."""

from pydantic import BaseModel


class ChunkMetadata(BaseModel):
    """Metadata attached to every indexed text chunk."""

    document_id: str
    source_filename: str
    title_year: int
    title_number: int
    part: str
    subpart: str | None = None
    section: str | None = None
    appendix: str | None = None
    page_start: int
    page_end: int
    parent_section_id: str
    chunk_id: str
    citation_label: str
    embedding_model: str
    parser_version: str


class EvidenceChunk(BaseModel):
    """A single piece of evidence returned by the retrieval layer."""

    chunk_id: str
    citation_label: str
    text: str
    parent_section_id: str
    score: float
    metadata: ChunkMetadata


class QueryRequest(BaseModel):
    """Incoming question from the user."""

    question: str
    title_filter: int | None = None
    part_filter: str | None = None
    top_k: int = 10


class AnswerResponse(BaseModel):
    """Structured answer produced by the QA pipeline."""

    status: str  # AnswerStatus value
    answer_markdown: str
    citations: list[dict]
    limitations: list[str]
    reasoning_summary: str
    query_id: str
    evidence_chunks: list[EvidenceChunk]


class FeedbackRequest(BaseModel):
    """User feedback on a previous answer."""

    query_id: str
    question: str
    answer_status: str
    is_useful: bool
    is_grounded: bool
    comment: str = ""
