"""Domain model representing a legal question submitted by a user."""

from dataclasses import dataclass


@dataclass
class LegalQuery:
    """A structured legal query with optional filters.

    Attributes:
        question: The natural-language question from the user.
        query_id: Unique identifier for this query session.
        title_filter: Optional CFR title number to restrict search scope.
        part_filter: Optional CFR part identifier to restrict search scope.
        top_k: Maximum number of evidence chunks to retrieve.
    """

    question: str
    query_id: str
    title_filter: int | None = None
    part_filter: str | None = None
    top_k: int = 10
