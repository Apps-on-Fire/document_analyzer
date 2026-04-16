"""Internal DTOs used during answer assembly.

These models carry intermediate data between the LLM response parser and the
final AnswerResponse builder. They are not exposed on the API surface.
"""

from pydantic import BaseModel


class RawLLMCitation(BaseModel):
    """A single citation as returned by the LLM before validation."""

    chunk_id: str
    citation_label: str


class ParsedLLMResponse(BaseModel):
    """Structured representation of the LLM JSON output.

    This is the shape we expect the model to return after prompt-guided
    generation.
    """

    status: str
    answer_markdown: str
    citations: list[RawLLMCitation]
    limitations: list[str]
    reasoning_summary: str
