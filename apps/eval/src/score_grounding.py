"""Grounding quality scoring for the legal document analysis evaluation harness.

Measures how well the generated answer is grounded in the retrieved evidence
by checking citation precision, keyword coverage, status correctness, and
claim-level groundedness.
"""

from __future__ import annotations

import logging
import re

import httpx

logger = logging.getLogger(__name__)


def citation_precision(
    answer_citations: list[dict],
    retrieved_chunk_ids: list[str],
) -> float:
    """What fraction of answer citations reference actual retrieved chunks."""
    if not answer_citations:
        return 1.0
    retrieved_set = set(retrieved_chunk_ids)
    hits = sum(
        1
        for c in answer_citations
        if str(c.get("chunk_id") or c.get("id") or "") in retrieved_set
    )
    return hits / len(answer_citations)


def keyword_coverage(
    answer_text: str,
    expected_keywords: list[str],
) -> float:
    """What fraction of expected keywords appear in the answer (case-insensitive)."""
    if not expected_keywords:
        return 1.0
    lower_answer = answer_text.lower()
    hits = sum(1 for kw in expected_keywords if kw.lower() in lower_answer)
    return hits / len(expected_keywords)


def status_correctness(actual_status: str, expected_status: str) -> bool:
    """Whether the answer status matches expected (case-insensitive)."""
    return actual_status.strip().lower() == expected_status.strip().lower()


def _split_sentences(text: str) -> list[str]:
    """Split text into sentences using a simple regex heuristic."""
    raw = re.split(r"(?<=[.!?])\s+", text.strip())
    return [s.strip() for s in raw if len(s.strip()) > 10]


def _build_evidence_word_set(evidence_texts: list[str]) -> set[str]:
    """Extract all 3+ letter words from combined evidence texts."""
    combined = " ".join(evidence_texts).lower()
    return set(re.findall(r"\b[a-z]{3,}\b", combined))


def _score_sentence(sentence: str, evidence_words: set[str]) -> dict:
    """Score a single sentence against the evidence word set."""
    sentence_words = set(re.findall(r"\b[a-z]{3,}\b", sentence.lower()))
    if not sentence_words:
        return {"claim": sentence, "grounded": True, "overlap": 1.0}
    overlap = len(sentence_words & evidence_words) / len(sentence_words)
    return {"claim": sentence, "grounded": overlap >= 0.5, "overlap": round(overlap, 3)}


def groundedness_check(
    answer_text: str,
    evidence_texts: list[str],
) -> dict:
    """Check if answer claims are supported by evidence.

    Returns per-claim grounded/ungrounded detail and an overall ratio.
    """
    sentences = _split_sentences(answer_text)
    if not sentences:
        return {
            "total_claims": 0,
            "grounded": 0,
            "ungrounded": 0,
            "grounded_ratio": 1.0,
            "details": [],
        }

    evidence_words = _build_evidence_word_set(evidence_texts)
    details = [_score_sentence(s, evidence_words) for s in sentences]
    grounded_count = sum(1 for d in details if d["grounded"])
    total = len(sentences)
    return {
        "total_claims": total,
        "grounded": grounded_count,
        "ungrounded": total - grounded_count,
        "grounded_ratio": round(grounded_count / total, 3) if total else 1.0,
        "details": details,
    }


def _query_api(client: httpx.Client, question: str) -> dict | None:
    """POST a question to the query API; return response body or None."""
    try:
        response = client.post("/api/v1/query", json={"question": question})
        response.raise_for_status()
        return response.json()
    except httpx.HTTPError as exc:
        logger.warning("HTTP error querying API: %s", exc)
        return None


def _extract_response_fields(body: dict) -> dict:
    """Extract answer text, status, citations, chunk ids, and evidence."""
    chunks = body.get("retrieved_chunks", body.get("chunks", []))
    return {
        "answer_text": body.get("answer", body.get("text", "")),
        "actual_status": body.get("status", "unknown"),
        "citations": body.get("citations", []),
        "chunk_ids": [str(c.get("chunk_id") or c.get("id", "")) for c in chunks],
        "evidence_texts": [c.get("text", c.get("content", "")) for c in chunks],
    }


def _make_error_result(case_id: str) -> dict:
    """Build an error result dict for a failed API call."""
    return {
        "id": case_id,
        "error": "API request failed",
        "citation_precision": 0.0,
        "keyword_coverage": 0.0,
        "status_correct": False,
        "grounded_ratio": 0.0,
    }


def _score_single_case(case: dict, client: httpx.Client) -> dict:
    """Score grounding metrics for one eval case."""
    case_id: str = case["id"]
    body = _query_api(client, case["question"])
    if body is None:
        return _make_error_result(case_id)

    fields = _extract_response_fields(body)
    expected_st = case.get("expected_status", "success")
    citation_pat = case.get("expected_citation_pattern", "")
    gc = groundedness_check(fields["answer_text"], fields["evidence_texts"])

    citation_match = True
    if citation_pat and fields["actual_status"].lower() == "success":
        citation_match = bool(re.search(citation_pat, fields["answer_text"]))

    return {
        "id": case_id,
        "citation_precision": citation_precision(
            fields["citations"], fields["chunk_ids"]
        ),
        "keyword_coverage": keyword_coverage(
            fields["answer_text"], case.get("expected_keywords_in_answer", [])
        ),
        "status_correct": status_correctness(fields["actual_status"], expected_st),
        "grounded_ratio": gc["grounded_ratio"],
        "citation_pattern_match": citation_match,
        "expected_status": expected_st,
        "actual_status": fields["actual_status"],
    }


def _aggregate_scores(per_case: list[dict], total: int) -> dict:
    """Compute mean grounding scores across all cases."""
    count = total or 1
    return {
        "mean_citation_precision": sum(
            c.get("citation_precision", 0.0) for c in per_case
        )
        / count,
        "mean_keyword_coverage": sum(c.get("keyword_coverage", 0.0) for c in per_case)
        / count,
        "status_accuracy": sum(1 for c in per_case if c.get("status_correct", False))
        / count,
        "mean_grounded_ratio": sum(c.get("grounded_ratio", 0.0) for c in per_case)
        / count,
        "total_cases": total,
    }


def evaluate_grounding(
    eval_cases: list[dict],
    api_url: str,
    timeout: float = 30.0,
) -> dict:
    """Run all grounding eval cases and return aggregate metrics.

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
        Per-case results and aggregate grounding metrics.
    """
    per_case: list[dict] = []
    with httpx.Client(base_url=api_url, timeout=timeout) as client:
        for case in eval_cases:
            per_case.append(_score_single_case(case, client))

    return {
        "per_case": per_case,
        "aggregate": _aggregate_scores(per_case, len(eval_cases)),
    }
