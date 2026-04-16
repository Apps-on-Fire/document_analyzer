"""File-based implementation of the PromptStore port.

Loads versioned prompt charters from YAML files on disk.
"""

import logging
from pathlib import Path

import yaml

from src.domain.ports.prompt_store import PromptStore

logger = logging.getLogger(__name__)

_DEFAULT_ACTIVE_VERSION = "legal_qa_v1"


class FilePromptStore(PromptStore):
    """Prompt store backed by YAML files in a directory.

    Each charter is stored as ``{version}.yaml`` inside the prompts directory.

    Args:
        prompts_dir: Path to the directory containing charter YAML files.
        active_version: The version identifier to treat as current.
    """

    def __init__(
        self,
        prompts_dir: str,
        active_version: str = _DEFAULT_ACTIVE_VERSION,
    ) -> None:
        self._prompts_dir = Path(prompts_dir)
        self._active_version = active_version

    def load_charter(self, version: str) -> dict:
        """Load a prompt charter from a YAML file.

        Args:
            version: The version identifier (e.g. "legal_qa_v1").

        Returns:
            A dictionary with the parsed charter content.

        Raises:
            FileNotFoundError: If the charter YAML file does not exist.
        """
        charter_path = self._prompts_dir / f"{version}.yaml"
        if not charter_path.exists():
            raise FileNotFoundError(f"Prompt charter not found: {charter_path}")

        logger.info("Loading charter from %s", charter_path)
        with open(charter_path, encoding="utf-8") as fh:
            return yaml.safe_load(fh)

    def get_active_version(self) -> str:
        """Return the currently active prompt charter version.

        Returns:
            The active version string.
        """
        return self._active_version
