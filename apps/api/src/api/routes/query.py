"""Query and feedback API endpoints.

Handles incoming legal questions, orchestrates retrieval and answer
generation, and accepts user feedback on answers.
"""

import logging
import uuid

from fastapi import APIRouter, Depends

from src.api.dependencies import (
    get_feedback_store,
    get_llm,
    get_prompt_store,
    get_retriever,
)
from src.application.dto.query_dto import (
    AnswerResponse,
    EvidenceChunkDTO,
    FeedbackRequest,
    FeedbackResponse,
    QueryRequest,
)
from src.application.services.generate_grounded_answer import generate
from src.application.services.retrieve_authority import retrieve
from src.domain.models.query import LegalQuery
from src.domain.ports.feedback_store import FeedbackStore
from src.domain.ports.llm import LLMPort
from src.domain.ports.prompt_store import PromptStore
from src.domain.ports.retriever import Retriever

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["query"])


def _build_answer_response(
    answer: "src.domain.models.answer.GroundedAnswer",
) -> AnswerResponse:
    """Convert a domain GroundedAnswer into the API response DTO.

    Args:
        answer: The domain answer object.

    Returns:
        An AnswerResponse ready for JSON serialisation.
    """
    evidence_dtos = [
        EvidenceChunkDTO(
            chunk_id=chunk.chunk_id,
            citation_label=chunk.citation_label,
            text=chunk.text,
            parent_section_id=chunk.parent_section_id,
            score=chunk.score,
            metadata=chunk.metadata,
        )
        for chunk in answer.evidence_used
    ]

    return AnswerResponse(
        status=answer.status,
        answer_markdown=answer.answer_markdown,
        citations=answer.citations,
        limitations=answer.limitations,
        reasoning_summary=answer.reasoning_summary,
        query_id=answer.query_id,
        evidence_chunks=evidence_dtos,
    )


@router.post("/query", response_model=AnswerResponse)
def submit_query(
    request: QueryRequest,
    retriever: Retriever = Depends(get_retriever),
    llm: LLMPort = Depends(get_llm),
    prompt_store: PromptStore = Depends(get_prompt_store),
) -> AnswerResponse:
    """Accept a legal question and return a grounded answer.

    Args:
        request: The incoming query request body.
        retriever: Injected retriever dependency.
        llm: Injected LLM dependency.
        prompt_store: Injected prompt store dependency.

    Returns:
        A structured answer with citations and evidence.
    """
    query_id = str(uuid.uuid4())
    logger.info("Received query %s: %s", query_id, request.question[:80])

    legal_query = LegalQuery(
        question=request.question,
        query_id=query_id,
        title_filter=request.title_filter,
        part_filter=request.part_filter,
        top_k=request.top_k,
    )

    evidence = retrieve(legal_query, retriever)
    answer = generate(legal_query, evidence, llm, prompt_store)

    return _build_answer_response(answer)


@router.post("/feedback", response_model=FeedbackResponse)
def submit_feedback(
    request: FeedbackRequest,
    feedback_store: FeedbackStore = Depends(get_feedback_store),
) -> FeedbackResponse:
    """Record user feedback on a previous answer.

    Args:
        request: The feedback request body.
        feedback_store: Injected feedback store dependency.

    Returns:
        An acknowledgement indicating whether the feedback was saved.
    """
    logger.info("Received feedback for query %s", request.query_id)

    is_saved = feedback_store.save_feedback(
        query_id=request.query_id,
        question=request.question,
        answer_status=request.answer_status,
        is_useful=request.is_useful,
        is_grounded=request.is_grounded,
        comment=request.comment,
    )

    if is_saved:
        return FeedbackResponse(
            is_success=True,
            message="Feedback recorded successfully.",
        )
    return FeedbackResponse(
        is_success=False,
        message="Failed to save feedback. Please try again.",
    )


@router.get("/query/{query_id}", response_model=AnswerResponse | dict)
def get_query_result(query_id: str) -> dict:
    """Retrieve a previous query result by its identifier.

    This is a placeholder that returns a not-found message until query
    result persistence is implemented.

    Args:
        query_id: The unique query identifier.

    Returns:
        The stored query result, or a not-found message.
    """
    logger.info("Looking up stored result for query %s", query_id)
    return {
        "status": "not_found",
        "message": f"Query result storage not yet implemented for {query_id}.",
    }
