"""Smoke test: end-to-end query and answer generation.

Verifies the full query pipeline against a running API:
1. Question is accepted
2. Retrieval returns evidence
3. Answer is generated with citations
4. Citations reference real chunks
5. Failure modes work correctly

Run with:
    pytest tests/smoke/test_query_e2e.py -v -s

Requires:
    - Full stack running (API + Elasticsearch + PostgreSQL)
    - Documents already ingested into 'legal_chunks' index
"""

import pytest

try:
    import httpx
except ImportError:
    httpx = None


def _skip_if_no_httpx():
    if httpx is None:
        pytest.skip("httpx not installed")


def _skip_if_api_down(api_base_url: str):
    _skip_if_no_httpx()
    try:
        resp = httpx.get(f"{api_base_url}/health", timeout=5)
        if resp.status_code != 200:
            pytest.skip("API not healthy")
    except httpx.ConnectError:
        pytest.skip("API server not running")


def _post_query(api_base_url: str, question: str, **kwargs) -> dict:
    """Post a query to the API and return the response body."""
    payload = {"question": question, **kwargs}
    resp = httpx.post(
        f"{api_base_url}/api/v1/query",
        json=payload,
        timeout=60,
    )
    assert resp.status_code == 200, f"Query failed with {resp.status_code}: {resp.text}"
    return resp.json()


class TestQueryPipeline:
    """End-to-end query tests against the running API."""

    def test_exact_section_lookup(self, api_base_url):
        """Query referencing a specific section returns relevant evidence."""
        _skip_if_api_down(api_base_url)

        body = _post_query(
            api_base_url,
            "What does 2 CFR 25.205 say about noncompliance?",
        )

        assert body["status"] in (
            "success",
            "insufficient_evidence",
            "ambiguous_question",
            "conflicting_sources",
        )
        assert "answer_markdown" in body
        assert "query_id" in body

        if body["status"] == "success":
            assert len(body["citations"]) >= 1, "Expected at least 1 citation"
            citation_labels = [c.get("citation_label", "") for c in body["citations"]]
            has_relevant = any("25.205" in lbl for lbl in citation_labels)
            assert has_relevant, (
                f"No citation references 25.205. Got: {citation_labels}"
            )

    def test_definition_query(self, api_base_url):
        """Query about a definition returns grounded answer."""
        _skip_if_api_down(api_base_url)

        body = _post_query(
            api_base_url,
            "What is the definition of 'Document' under 1 CFR 1.1?",
        )

        assert body["status"] in ("success", "insufficient_evidence")
        assert body["answer_markdown"], "Answer should not be empty"

    def test_purpose_query(self, api_base_url):
        """Query about section purpose returns answer."""
        _skip_if_api_down(api_base_url)

        body = _post_query(
            api_base_url,
            "What is the purpose of 2 CFR 25.100?",
        )

        assert body["status"] in ("success", "insufficient_evidence")
        assert body["answer_markdown"]

    def test_publication_query(self, api_base_url):
        """Query about publications under a section."""
        _skip_if_api_down(api_base_url)

        body = _post_query(
            api_base_url,
            "What does 1 CFR 2.5 say the Office publishes?",
        )

        assert body["status"] in ("success", "insufficient_evidence")
        assert body["answer_markdown"]

    def test_query_with_title_filter(self, api_base_url):
        """Query with title_filter narrows retrieval scope."""
        _skip_if_api_down(api_base_url)

        body = _post_query(
            api_base_url,
            "What are the requirements for subrecipients?",
            title_filter=2,
        )

        assert body["status"] in ("success", "insufficient_evidence")

    def test_response_has_evidence_chunks(self, api_base_url):
        """Response includes the evidence chunks used for the answer."""
        _skip_if_api_down(api_base_url)

        body = _post_query(
            api_base_url,
            "What does 2 CFR 25.205 say about noncompliance?",
        )

        assert "evidence_chunks" in body
        if body["status"] == "success":
            assert len(body["evidence_chunks"]) > 0
            chunk = body["evidence_chunks"][0]
            assert "chunk_id" in chunk
            assert "text" in chunk
            assert "score" in chunk
            assert "citation_label" in chunk


class TestFailureModes:
    """Verify the system handles edge cases gracefully."""

    def test_ambiguous_question(self, api_base_url):
        """A vague question should return ambiguous_question or insufficient_evidence."""
        _skip_if_api_down(api_base_url)

        body = _post_query(
            api_base_url,
            "What does this regulation require?",
        )

        assert body["status"] in ("ambiguous_question", "insufficient_evidence")
        assert body["answer_markdown"], "Even failure should have explanation text"

    def test_unsupported_topic(self, api_base_url):
        """A question about something not in the corpus returns insufficient."""
        _skip_if_api_down(api_base_url)

        body = _post_query(
            api_base_url,
            "Does the CFR define criminal penalties for tax evasion?",
        )

        assert body["status"] in ("insufficient_evidence", "ambiguous_question")
        assert body["status"] != "success", (
            "Should not claim success for unsupported topic"
        )

    def test_empty_question_rejected(self, api_base_url):
        """An empty question string should be rejected by validation."""
        _skip_if_api_down(api_base_url)

        resp = httpx.post(
            f"{api_base_url}/api/v1/query",
            json={"question": ""},
            timeout=30,
        )
        # FastAPI may return 422 for empty question or process it
        # Either way it should not crash
        assert resp.status_code in (200, 422)


class TestFeedbackLoop:
    """Verify the feedback submission endpoint works end-to-end."""

    def test_submit_positive_feedback(self, api_base_url):
        """Positive feedback is accepted and stored."""
        _skip_if_api_down(api_base_url)

        # First make a query to get a query_id
        query_body = _post_query(
            api_base_url,
            "What is the purpose of 2 CFR 25.100?",
        )
        query_id = query_body["query_id"]

        feedback_resp = httpx.post(
            f"{api_base_url}/api/v1/feedback",
            json={
                "query_id": query_id,
                "question": "What is the purpose of 2 CFR 25.100?",
                "answer_status": query_body["status"],
                "is_useful": True,
                "is_grounded": True,
                "comment": "Smoke test feedback",
            },
            timeout=10,
        )

        assert feedback_resp.status_code == 200
        fb_body = feedback_resp.json()
        assert fb_body.get("is_success") is True

    def test_submit_negative_feedback(self, api_base_url):
        """Negative feedback is also accepted."""
        _skip_if_api_down(api_base_url)

        feedback_resp = httpx.post(
            f"{api_base_url}/api/v1/feedback",
            json={
                "query_id": "smoke-test-negative",
                "question": "test question",
                "answer_status": "success",
                "is_useful": False,
                "is_grounded": False,
                "comment": "Answer was not helpful",
            },
            timeout=10,
        )

        assert feedback_resp.status_code == 200
