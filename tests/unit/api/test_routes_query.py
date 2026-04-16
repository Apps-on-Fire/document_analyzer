"""Tests for query and feedback API routes using FastAPI TestClient."""

from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from src.api.dependencies import (
    get_feedback_store,
    get_llm,
    get_prompt_store,
    get_retriever,
)
from src.domain.models.answer import GroundedAnswer
from src.domain.models.evidence import EvidenceChunk
from src.main import app


def _chunk(chunk_id: str = "chunk-1", score: float = 0.9) -> EvidenceChunk:
    """Create a minimal EvidenceChunk."""
    return EvidenceChunk(
        chunk_id=chunk_id,
        citation_label="14 CFR 25.205",
        text="Sample text.",
        parent_section_id="sec-1",
        score=score,
        metadata={"title": 14},
    )


@pytest.fixture()
def test_client(mock_retriever, mock_llm, mock_prompt_store, mock_feedback_store):
    """FastAPI TestClient with all dependencies overridden."""
    app.dependency_overrides[get_retriever] = lambda: mock_retriever
    app.dependency_overrides[get_llm] = lambda: mock_llm
    app.dependency_overrides[get_prompt_store] = lambda: mock_prompt_store
    app.dependency_overrides[get_feedback_store] = lambda: mock_feedback_store

    client = TestClient(app)
    yield client

    app.dependency_overrides.clear()


class TestSubmitQuery:
    """Tests for POST /api/v1/query."""

    @patch("src.api.routes.query.generate")
    @patch("src.api.routes.query.retrieve")
    def test_successful_query(self, mock_retrieve, mock_generate, test_client):
        """Successful query returns 200 with expected structure."""
        evidence = [_chunk()]
        mock_retrieve.return_value = evidence
        mock_generate.return_value = GroundedAnswer(
            status="success",
            answer_markdown="The answer.",
            citations=[{"chunk_id": "chunk-1", "citation_label": "14 CFR 25.205"}],
            limitations=[],
            reasoning_summary="Reasoning.",
            query_id="q-1",
            evidence_used=evidence,
        )

        response = test_client.post(
            "/api/v1/query",
            json={"question": "What is the wing-load requirement?"},
        )

        assert response.status_code == 200
        response_body = response.json()
        assert response_body["status"] == "success"
        assert response_body["answer_markdown"] == "The answer."
        assert len(response_body["citations"]) == 1
        assert len(response_body["evidence_chunks"]) == 1
        assert "query_id" in response_body

    @patch("src.api.routes.query.generate")
    @patch("src.api.routes.query.retrieve")
    def test_query_with_filters(self, mock_retrieve, mock_generate, test_client):
        """Query with title and part filters is accepted."""
        mock_retrieve.return_value = []
        mock_generate.return_value = GroundedAnswer(
            status="insufficient_evidence",
            answer_markdown="No data.",
            citations=[],
            limitations=[],
            reasoning_summary="",
            query_id="q-1",
            evidence_used=[],
        )

        response = test_client.post(
            "/api/v1/query",
            json={
                "question": "Test?",
                "title_filter": 14,
                "part_filter": "25",
                "top_k": 3,
            },
        )

        assert response.status_code == 200

    def test_missing_question_returns_422(self, test_client):
        """Missing required question field returns 422."""
        response = test_client.post("/api/v1/query", json={})
        assert response.status_code == 422


class TestSubmitFeedback:
    """Tests for POST /api/v1/feedback."""

    def test_successful_feedback(self, test_client, mock_feedback_store):
        """Successful feedback returns is_success=True."""
        mock_feedback_store.save_feedback.return_value = True

        response = test_client.post(
            "/api/v1/feedback",
            json={
                "query_id": "q-1",
                "question": "What?",
                "answer_status": "success",
                "is_useful": True,
                "is_grounded": True,
                "comment": "Great!",
            },
        )

        assert response.status_code == 200
        response_body = response.json()
        assert response_body["is_success"] is True

    def test_failed_feedback(self, test_client, mock_feedback_store):
        """Failed save returns is_success=False."""
        mock_feedback_store.save_feedback.return_value = False

        response = test_client.post(
            "/api/v1/feedback",
            json={
                "query_id": "q-1",
                "question": "What?",
                "answer_status": "success",
                "is_useful": True,
                "is_grounded": True,
            },
        )

        assert response.status_code == 200
        response_body = response.json()
        assert response_body["is_success"] is False


class TestGetQueryResult:
    """Tests for GET /api/v1/query/{query_id}."""

    def test_returns_not_implemented(self, test_client):
        """Placeholder endpoint returns not_found status."""
        response = test_client.get("/api/v1/query/q-123")

        assert response.status_code == 200
        response_body = response.json()
        assert response_body["status"] == "not_found"
        assert "q-123" in response_body["message"]
