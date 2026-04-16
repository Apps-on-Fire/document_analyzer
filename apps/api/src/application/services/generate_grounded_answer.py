"""Service that generates a grounded answer from evidence using an LLM.

Orchestrates prompt loading, LLM generation, response parsing, and
citation validation to produce a verified GroundedAnswer.
"""

import json
import logging

from src.application.dto.answer_dto import ParsedLLMResponse
from src.application.services.assemble_citations import validate_citations
from src.application.services.load_prompt_charter import (
    build_system_prompt,
    load_charter,
)
from src.domain.models.answer import GroundedAnswer
from src.domain.models.evidence import EvidenceChunk
from src.domain.models.query import LegalQuery
from src.domain.ports.llm import LLMPort
from src.domain.ports.prompt_store import PromptStore

logger = logging.getLogger(__name__)

_SCORE_THRESHOLD = 0.005


def _has_sufficient_evidence(evidence: list[EvidenceChunk]) -> bool:
    """Check whether any evidence chunk scores above the relevance threshold."""
    return any(chunk.score > _SCORE_THRESHOLD for chunk in evidence)


def _build_insufficient_evidence_answer(
    query: LegalQuery,
    evidence: list[EvidenceChunk],
) -> GroundedAnswer:
    """Build a structured insufficient-evidence response."""
    return GroundedAnswer(
        status="insufficient_evidence",
        answer_markdown=(
            "The available regulatory text does not contain sufficient "
            "information to answer this question. The retrieved sections "
            "are topically related but do not directly address the "
            "specific point raised."
        ),
        citations=[],
        limitations=["No evidence scored above the relevance threshold."],
        reasoning_summary="Evidence retrieval returned low-confidence results.",
        query_id=query.query_id,
        evidence_used=evidence,
    )


def _parse_llm_response(raw_text: str) -> ParsedLLMResponse:
    """Parse the raw JSON string returned by the LLM.

    Args:
        raw_text: The JSON string from the model.

    Returns:
        A validated ParsedLLMResponse.

    Raises:
        ValueError: If the response cannot be parsed or validated.
    """
    parsed = json.loads(raw_text)
    return ParsedLLMResponse(**parsed)


def _build_error_answer(
    query: LegalQuery,
    evidence: list[EvidenceChunk],
    error_message: str,
) -> GroundedAnswer:
    """Build a structured error response when LLM parsing fails."""
    logger.error("LLM response parsing failed: %s", error_message)
    return GroundedAnswer(
        status="insufficient_evidence",
        answer_markdown=(
            "An error occurred while generating the answer. "
            "Please try again or rephrase your question."
        ),
        citations=[],
        limitations=[f"LLM response error: {error_message}"],
        reasoning_summary="Answer generation failed during response parsing.",
        query_id=query.query_id,
        evidence_used=evidence,
    )


def generate(
    query: LegalQuery,
    evidence: list[EvidenceChunk],
    llm: LLMPort,
    prompt_store: PromptStore,
) -> GroundedAnswer:
    """Generate a grounded answer for the given query and evidence.

    Args:
        query: The legal query being answered.
        evidence: Retrieved evidence chunks.
        llm: The LLM port for text generation.
        prompt_store: The prompt charter store.

    Returns:
        A GroundedAnswer with validated citations.
    """
    if not evidence or not _has_sufficient_evidence(evidence):
        logger.info(
            "Insufficient evidence for query %s, skipping LLM call",
            query.query_id,
        )
        return _build_insufficient_evidence_answer(query, evidence)

    version = prompt_store.get_active_version()
    charter = load_charter(prompt_store, version)
    system_prompt = build_system_prompt(charter, evidence)

    try:
        raw_response = llm.generate(system_prompt, query.question)
    except Exception as exc:
        return _build_error_answer(query, evidence, str(exc))

    try:
        parsed = _parse_llm_response(raw_response)
    except (json.JSONDecodeError, ValueError, KeyError) as exc:
        return _build_error_answer(query, evidence, str(exc))

    valid_citations = validate_citations(parsed.citations, evidence)

    return GroundedAnswer(
        status=parsed.status,
        answer_markdown=parsed.answer_markdown,
        citations=valid_citations,
        limitations=parsed.limitations,
        reasoning_summary=parsed.reasoning_summary,
        query_id=query.query_id,
        evidence_used=evidence,
    )
