"""Citation assembly and validation service.

Takes raw LLM citations and validates them against the actual retrieved
evidence, removing hallucinated references and deduplicating.
"""

import logging

from src.application.dto.answer_dto import RawLLMCitation
from src.domain.models.evidence import EvidenceChunk

logger = logging.getLogger(__name__)


def validate_citations(
    raw_citations: list[RawLLMCitation],
    evidence: list[EvidenceChunk],
) -> list[dict]:
    """Validate LLM citations against retrieved evidence.

    Each citation must reference a chunk_id that actually exists in the
    retrieved evidence. Hallucinated citations are silently removed.

    Args:
        raw_citations: Citations produced by the LLM.
        evidence: The evidence chunks that were provided to the LLM.

    Returns:
        A deduplicated list of validated citation dicts.
    """
    known_ids = {chunk.chunk_id for chunk in evidence}
    label_lookup = {chunk.chunk_id: chunk.citation_label for chunk in evidence}

    seen: set[str] = set()
    validated: list[dict] = []

    for citation in raw_citations:
        if citation.chunk_id not in known_ids:
            logger.warning(
                "Removing hallucinated citation for chunk_id '%s'",
                citation.chunk_id,
            )
            continue

        if citation.chunk_id in seen:
            continue

        seen.add(citation.chunk_id)
        validated.append(
            {
                "chunk_id": citation.chunk_id,
                "citation_label": label_lookup.get(
                    citation.chunk_id,
                    citation.citation_label,
                ),
            }
        )

    logger.info(
        "Validated %d citations from %d raw (removed %d)",
        len(validated),
        len(raw_citations),
        len(raw_citations) - len(validated),
    )
    return validated
