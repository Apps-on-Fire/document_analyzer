"""Port defining the contract for user feedback persistence."""

from abc import ABC, abstractmethod


class FeedbackStore(ABC):
    """Abstract store for persisting user feedback on answers."""

    @abstractmethod
    def save_feedback(
        self,
        query_id: str,
        question: str,
        answer_status: str,
        is_useful: bool,
        is_grounded: bool,
        comment: str,
    ) -> bool:
        """Persist a feedback record.

        Args:
            query_id: The query this feedback relates to.
            question: The original question text.
            answer_status: The answer status that was returned.
            is_useful: Whether the user found the answer useful.
            is_grounded: Whether the user considers the answer grounded.
            comment: Free-text comment from the user.

        Returns:
            True if the feedback was saved successfully.
        """
        ...
