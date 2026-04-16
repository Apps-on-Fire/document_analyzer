"""Domain model for a grounded answer produced by the QA pipeline."""

from __future__ import annotations

from dataclasses import dataclass

from src.domain.models.evidence import EvidenceChunk


@dataclass
class GroundedAnswer:
    """The final answer returned to the caller.

    Attributes:
        status: Outcome status (success, insufficient_evidence, etc.).
        answer_markdown: Markdown-formatted answer text with citations.
        citations: List of citation dicts with chunk_id and citation_label.
        limitations: Caveats or limitations noted by the LLM.
        reasoning_summary: Brief summary of the reasoning process.
        query_id: Identifier linking this answer back to its query.
        evidence_used: The evidence chunks that supported this answer.
    """

    status: str
    answer_markdown: str
    citations: list[dict]
    limitations: list[str]
    reasoning_summary: str
    query_id: str
    evidence_used: list[EvidenceChunk]
