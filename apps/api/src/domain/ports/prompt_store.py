"""Port defining the contract for prompt charter storage."""

from abc import ABC, abstractmethod


class PromptStore(ABC):
    """Abstract store for loading versioned prompt charters."""

    @abstractmethod
    def load_charter(self, version: str) -> dict:
        """Load a prompt charter by version identifier.

        Args:
            version: The version string (e.g. "legal_qa_v1").

        Returns:
            A dictionary containing the parsed charter definition.
        """
        ...

    @abstractmethod
    def get_active_version(self) -> str:
        """Return the currently active prompt charter version.

        Returns:
            The version string of the active charter.
        """
        ...
