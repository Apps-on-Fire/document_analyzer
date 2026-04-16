"""Retrieval quality scoring for the legal document analysis evaluation harness.

Measures how well the retrieval pipeline surfaces the correct regulatory
sections for a given question by computing recall-at-k and MRR metrics.
"""

from __future__ import annotations

import logging
import re

import httpx

logger = logging.getLogger(__name__)


def _extract_section_id(chunk: dict) -> str | None:
    """Extract the section identifier from a retrieved chunk's metadata."""
    if "section_id" in chunk:
        return str(chunk["section_id"])
    if "section" in chunk:
        return str(chunk["section"])

    source: str = chunk.get("source", "") or chunk.get("metadata", {}).get("source", "")
    match = re.search(r"(\d+\.\d+)", source)
    if match:
        return match.group(1)
    return None


def _collect_section_ids(chunks: list[dict], k: int) -> set[str]:
    """Collect unique section ids from the first *k* chunks."""
    ids: set[str] = set()
    for chunk in chunks[:k]:
        sid = _extract_section_id(chunk)
        if sid is not None:
            ids.add(sid)
    return ids


def section_recall_at_k(
    retrieved_chunks: list[dict],
    gold_sections: list[str],
    k: int = 5,
) -> float:
    """What fraction of gold sections appear in the top-k retrieved chunks."""
    if not gold_sections:
        return 1.0
    found = _collect_section_ids(retrieved_chunks, k)
    hits = sum(1 for gs in gold_sections if gs in found)
    return hits / len(gold_sections)


def chunk_recall_at_k(
    retrieved_chunks: list[dict],
    gold_sections: list[str],
    k: int = 10,
) -> float:
    """What fraction of gold sections have at least one chunk in top-k."""
    return section_recall_at_k(retrieved_chunks, gold_sections, k=k)


def mean_reciprocal_rank(
    retrieved_chunks: list[dict],
    gold_sections: list[str],
) -> float:
    """MRR for the first gold-section hit in the retrieved list."""
    if not gold_sections:
        return 1.0
    gold_set = set(gold_sections)
    for rank, chunk in enumerate(retrieved_chunks, start=1):
        sid = _extract_section_id(chunk)
        if sid is not None and sid in gold_set:
            return 1.0 / rank
    return 0.0


def _query_api(client: httpx.Client, question: str) -> dict | None:
    """POST a question to the query API; return response body or None."""
    try:
        response = client.post("/api/v1/query", json={"question": question})
        response.raise_for_status()
        return response.json()
    except httpx.HTTPError as exc:
        logger.warning("HTTP error querying API: %s", exc)
        return None


def _score_single_case(case: dict, client: httpx.Client) -> dict:
    """Score retrieval metrics for one eval case."""
    case_id: str = case["id"]
    gold_sections: list[str] = case.get("expected_sections", [])

    body = _query_api(client, case["question"])
    if body is None:
        return {
            "id": case_id,
            "error": "API request failed",
            "recall_at_5": 0.0,
            "recall_at_10": 0.0,
            "mrr": 0.0,
        }

    chunks = body.get("retrieved_chunks", body.get("chunks", []))
    return {
        "id": case_id,
        "recall_at_5": section_recall_at_k(chunks, gold_sections, k=5),
        "recall_at_10": chunk_recall_at_k(chunks, gold_sections, k=10),
        "mrr": mean_reciprocal_rank(chunks, gold_sections),
        "num_chunks_returned": len(chunks),
    }


def _aggregate_scores(per_case: list[dict], total: int) -> dict:
    """Compute mean retrieval scores across all cases."""
    count = total or 1
    return {
        "mean_recall_at_5": sum(c.get("recall_at_5", 0.0) for c in per_case) / count,
        "mean_recall_at_10": sum(c.get("recall_at_10", 0.0) for c in per_case) / count,
        "mean_mrr": sum(c.get("mrr", 0.0) for c in per_case) / count,
        "total_cases": total,
    }


def evaluate_retrieval(
    eval_cases: list[dict],
    api_url: str,
    timeout: float = 30.0,
) -> dict:
    """Run all retrieval eval cases and return aggregate metrics.

    Parameters
    ----------
    eval_cases:
        List of eval case dicts loaded from ``eval_cases.yaml``.
    api_url:
        Base URL of the query API (e.g. ``http://localhost:8000``).
    timeout:
        HTTP request timeout in seconds.

    Returns
    -------
    dict
        Per-case results and aggregate recall@5, recall@10, and MRR.
    """
    per_case: list[dict] = []
    with httpx.Client(base_url=api_url, timeout=timeout) as client:
        for case in eval_cases:
            per_case.append(_score_single_case(case, client))

    return {
        "per_case": per_case,
        "aggregate": _aggregate_scores(per_case, len(eval_cases)),
    }
