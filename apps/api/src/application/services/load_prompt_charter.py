"""Service for loading prompt charters and building system prompts.

Reads YAML charter files and formats them with retrieved evidence so the LLM
receives a fully-assembled system prompt.
"""

import logging

from src.domain.models.evidence import EvidenceChunk
from src.domain.ports.prompt_store import PromptStore

logger = logging.getLogger(__name__)


def load_charter(prompt_store: PromptStore, version: str) -> dict:
    """Load a prompt charter from the store.

    Args:
        prompt_store: The prompt store implementation.
        version: Charter version identifier (e.g. "legal_qa_v1").

    Returns:
        A dictionary with the parsed charter definition.

    Raises:
        FileNotFoundError: If the charter file does not exist.
    """
    logger.info("Loading prompt charter version '%s'", version)
    return prompt_store.load_charter(version)


def format_evidence_block(evidence: list[EvidenceChunk]) -> str:
    """Format evidence chunks into a numbered text block for the system prompt.

    Each chunk is rendered as ``EVIDENCE[n]`` with its citation label and text.

    Args:
        evidence: The ranked evidence chunks to include.

    Returns:
        A formatted string block ready for template interpolation.
    """
    if not evidence:
        return "(No evidence available)"

    lines: list[str] = []
    for idx, chunk in enumerate(evidence, start=1):
        lines.append(
            f"EVIDENCE[{idx}]\n"
            f"  citation_label: {chunk.citation_label}\n"
            f"  chunk_id: {chunk.chunk_id}\n"
            f"  text: {chunk.text}\n"
        )
    return "\n".join(lines)


def build_system_prompt(
    charter: dict,
    evidence: list[EvidenceChunk],
) -> str:
    """Build the full system prompt by injecting evidence into the charter template.

    Args:
        charter: A parsed charter dict containing ``system_prompt_template``.
        evidence: The evidence chunks to embed in the prompt.

    Returns:
        The fully-rendered system prompt string.

    Raises:
        KeyError: If the charter is missing ``system_prompt_template``.
    """
    template = charter["system_prompt_template"]
    evidence_block = format_evidence_block(evidence)
    return template.format(evidence_block=evidence_block)
