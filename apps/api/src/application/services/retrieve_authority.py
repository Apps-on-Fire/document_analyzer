"""Service that orchestrates hybrid retrieval of legal evidence.

Combines exact citation lookup, BM25 lexical search, and vector similarity
search, merging results with Reciprocal Rank Fusion (RRF).
"""

import logging
import re
from collections import defaultdict

from src.domain.models.evidence import EvidenceChunk
from src.domain.models.query import LegalQuery
from src.domain.ports.retriever import Retriever

logger = logging.getLogger(__name__)

_SECTION_REF_PATTERN = re.compile(r"§\s*[\d]+\.[\d]+(?:\([a-zA-Z0-9]+\))*")


def reciprocal_rank_fusion(
    rankings: list[list[EvidenceChunk]],
    k: int = 60,
) -> list[EvidenceChunk]:
    """Merge multiple ranked lists using Reciprocal Rank Fusion.

    Each item's RRF score is the sum of ``1 / (k + rank)`` across all
    rankings in which it appears.

    Args:
        rankings: A list of ranked result lists to merge.
        k: Smoothing constant (default 60 per the original RRF paper).

    Returns:
        A single merged list sorted by RRF score descending.
    """
    scores: dict[str, float] = defaultdict(float)
    chunk_map: dict[str, EvidenceChunk] = {}

    for ranking in rankings:
        for rank, chunk in enumerate(ranking, start=1):
            scores[chunk.chunk_id] += 1.0 / (k + rank)
            if (
                chunk.chunk_id not in chunk_map
                or chunk.score > chunk_map[chunk.chunk_id].score
            ):
                chunk_map[chunk.chunk_id] = chunk

    sorted_ids = sorted(scores, key=lambda cid: scores[cid], reverse=True)
    merged: list[EvidenceChunk] = []
    for chunk_id in sorted_ids:
        chunk = chunk_map[chunk_id]
        merged.append(
            EvidenceChunk(
                chunk_id=chunk.chunk_id,
                citation_label=chunk.citation_label,
                text=chunk.text,
                parent_section_id=chunk.parent_section_id,
                score=scores[chunk_id],
                metadata=chunk.metadata,
            )
        )

    return merged


def _contains_section_reference(question: str) -> str | None:
    """Return the first section reference found in the question, or None."""
    match = _SECTION_REF_PATTERN.search(question)
    if match:
        return match.group(0).strip()
    return None


def _deduplicate(chunks: list[EvidenceChunk]) -> list[EvidenceChunk]:
    """Remove duplicate chunks keeping the highest-scored instance."""
    seen: set[str] = set()
    unique: list[EvidenceChunk] = []
    for chunk in chunks:
        if chunk.chunk_id not in seen:
            seen.add(chunk.chunk_id)
            unique.append(chunk)
    return unique


def _collect_rankings(
    query: LegalQuery,
    retriever: Retriever,
) -> list[list[EvidenceChunk]]:
    """Collect ranked result lists from all retrieval strategies.

    Runs citation lookup when a section reference is detected and always
    runs the full hybrid retrieval.

    Args:
        query: The structured legal query.
        retriever: A concrete retriever implementation.

    Returns:
        A list of ranked result lists ready for fusion.
    """
    rankings: list[list[EvidenceChunk]] = []

    section_ref = _contains_section_reference(query.question)
    if section_ref:
        logger.info(
            "Detected section reference '%s', running citation lookup",
            section_ref,
        )
        citation_results = retriever.retrieve(
            LegalQuery(
                question=section_ref,
                query_id=query.query_id,
                title_filter=query.title_filter,
                part_filter=query.part_filter,
                top_k=query.top_k,
            )
        )
        if citation_results:
            rankings.append(citation_results)

    full_results = retriever.retrieve(query)
    if full_results:
        rankings.append(full_results)

    return rankings


def _fuse_and_trim(
    rankings: list[list[EvidenceChunk]],
    top_k: int,
    query_id: str,
) -> list[EvidenceChunk]:
    """Fuse rankings with RRF, deduplicate, and trim to top_k.

    Args:
        rankings: Non-empty list of ranked result lists.
        top_k: Maximum number of results to return.
        query_id: Query identifier for logging.

    Returns:
        Deduplicated evidence chunks capped at top_k.
    """
    merged = reciprocal_rank_fusion(rankings)
    deduplicated = _deduplicate(merged)
    trimmed = deduplicated[:top_k]

    logger.info(
        "Retrieved %d chunks (from %d merged, %d deduplicated) for query %s",
        len(trimmed),
        len(merged),
        len(deduplicated),
        query_id,
    )
    return trimmed


def retrieve(
    query: LegalQuery,
    retriever: Retriever,
) -> list[EvidenceChunk]:
    """Orchestrate hybrid retrieval for a legal query.

    Collects results from multiple strategies, fuses them with RRF,
    deduplicates, and returns the top-k evidence chunks.

    Args:
        query: The structured legal query.
        retriever: A concrete retriever implementation.

    Returns:
        A deduplicated, ranked list of evidence chunks capped at query.top_k.
    """
    rankings = _collect_rankings(query, retriever)

    if not rankings:
        logger.warning(
            "No results from any retrieval strategy for query %s",
            query.query_id,
        )
        return []

    return _fuse_and_trim(rankings, query.top_k, query.query_id)
