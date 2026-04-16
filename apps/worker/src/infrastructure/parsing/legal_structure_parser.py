"""State-machine parser that builds a LegalNode tree from extracted PDF pages.

The parser:
1. Strips running headers, footers, and page numbers.
2. Normalizes text (merge wrapped lines, fix hyphenation).
3. Classifies each line using the heading classifier.
4. Builds a tree using the heading hierarchy.
"""

from __future__ import annotations

import logging
import re

from src.domain.models.legal_node import LegalNode
from src.domain.ports.text_extractor import PageBlock
from src.infrastructure.parsing.heading_classifier import classify_line
from src.infrastructure.parsing.heading_rules import (
    CFR_HEADER_RE,
    HEADING_HIERARCHY,
    HeadingLevel,
    PAGE_NUMBER_RE,
    RUNNING_AGENCY_RE,
    RUNNING_SECTION_RE,
    TOC_HEADER_RE,
    TOC_LINE_RE,
)

logger = logging.getLogger(__name__)

_PARAGRAPH_MARKER_RE = re.compile(r"^\s*\([a-z0-9ivxlcdm]+\)\s")


def _is_running_header(line: str) -> bool:
    """Check if a line is a running header that should be stripped."""
    stripped = line.strip()
    if not stripped:
        return False
    if CFR_HEADER_RE.match(stripped):
        return True
    if RUNNING_SECTION_RE.match(stripped):
        return True
    if RUNNING_AGENCY_RE.match(stripped):
        return True
    if PAGE_NUMBER_RE.match(stripped):
        return True
    return False


def _strip_page_artifacts(text: str) -> str:
    """Remove running headers, page numbers, and artifacts from page edges."""
    lines = text.split("\n")

    skip_top = 0
    for line in lines[:3]:
        if _is_running_header(line):
            skip_top += 1
        else:
            break

    skip_bottom = 0
    for line in reversed(lines[-3:]):
        if _is_running_header(line):
            skip_bottom += 1
        else:
            break

    end = len(lines) - skip_bottom if skip_bottom > 0 else len(lines)
    return "\n".join(lines[skip_top:end])


def _is_toc_block(lines: list[str]) -> bool:
    """Detect if a sequence of lines looks like a table of contents."""
    if not lines:
        return False
    toc_count = sum(1 for line in lines if TOC_LINE_RE.match(line))
    return toc_count > len(lines) * 0.5


def _merge_wrapped_lines(text: str) -> str:
    """Merge lines that are continuation of the previous line.

    A line is considered wrapped if the previous line lacks terminal
    punctuation and the current line starts lowercase and is not a
    paragraph marker.
    """
    lines = text.split("\n")
    if not lines:
        return text

    merged: list[str] = [lines[0]]
    for line in lines[1:]:
        stripped = line.strip()
        if not stripped:
            merged.append("")
            continue

        prev = merged[-1].rstrip()

        if _PARAGRAPH_MARKER_RE.match(stripped):
            merged.append(line)
            continue

        is_continuation = (
            prev and not prev.endswith((".", ":", ";", "—")) and stripped[0].islower()
        )
        if is_continuation:
            merged[-1] = prev + " " + stripped
        else:
            merged.append(line)

    return "\n".join(merged)


def _repair_hyphenation(text: str) -> str:
    """Fix words broken across lines by a hyphen."""
    return re.sub(r"(\w)-\n\s*(\w)", r"\1\2", text)


def _clean_page_text(page: PageBlock) -> str:
    """Apply all text cleaning steps to a single page."""
    text = _strip_page_artifacts(page.text)
    text = _repair_hyphenation(text)
    return _merge_wrapped_lines(text)


def _make_root(pages: list[PageBlock], document_id: str) -> LegalNode:
    """Create the root node for the document tree."""
    return LegalNode(
        heading_level=HeadingLevel.ROOT,
        title=f"Document {document_id}",
        page_start=pages[0].page_number if pages else 0,
        page_end=pages[-1].page_number if pages else 0,
    )


def _append_body_text(node: LegalNode, text: str, page_number: int) -> None:
    """Append body text to the current node and update page_end."""
    if node.text:
        node.text += "\n" + text
    else:
        node.text = text
    node.page_end = page_number


def _find_parent_for(level: str, current_node: LegalNode, root: LegalNode) -> LegalNode:
    """Walk up the tree to find the appropriate parent for a new heading."""
    level_priority = HEADING_HIERARCHY.get(level, 11)
    parent = current_node

    while parent is not root:
        parent_priority = HEADING_HIERARCHY.get(parent.heading_level, 11)
        if parent_priority < level_priority:
            break
        parent = parent.parent if parent.parent else root

    return parent


def _create_heading_node(
    level: str, line_text: str, metadata: dict[str, str], page_number: int
) -> LegalNode:
    """Create a new LegalNode for a detected heading."""
    return LegalNode(
        heading_level=level,
        title=line_text,
        page_start=page_number,
        page_end=page_number,
        section_number=metadata.get("section_number", ""),
        part_number=metadata.get("part_number", ""),
        subpart_label=metadata.get("subpart_label", ""),
        appendix_label=metadata.get("appendix_label", ""),
    )


def _process_page_lines(
    lines: list[str],
    page_number: int,
    current_node: LegalNode,
    root: LegalNode,
    is_in_toc: bool,
) -> tuple[LegalNode, bool]:
    """Classify and attach each line of a page to the tree.

    Returns:
        Updated (current_node, is_in_toc) state.
    """
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        if TOC_HEADER_RE.match(stripped):
            is_in_toc = True
            continue
        if is_in_toc:
            if TOC_LINE_RE.match(stripped):
                continue
            is_in_toc = False

        level, metadata = classify_line(stripped)

        if level == HeadingLevel.BODY:
            _append_body_text(current_node, stripped, page_number)
            continue

        new_node = _create_heading_node(level, stripped, metadata, page_number)
        parent = _find_parent_for(level, current_node, root)
        parent.add_child(new_node)
        current_node = new_node

    return current_node, is_in_toc


def parse(pages: list[PageBlock], document_id: str) -> LegalNode:
    """Parse extracted PDF pages into a LegalNode tree.

    Args:
        pages: List of PageBlock instances from the text extractor.
        document_id: Identifier for the source document.

    Returns:
        The root LegalNode containing the full document tree.
    """
    root = _make_root(pages, document_id)
    current_node = root
    is_in_toc = False

    for page in pages:
        cleaned_text = _clean_page_text(page)
        lines = cleaned_text.split("\n")

        if _is_toc_block(lines):
            logger.debug("Skipping TOC block on page %d", page.page_number)
            continue

        current_node, is_in_toc = _process_page_lines(
            lines, page.page_number, current_node, root, is_in_toc
        )

    logger.info(
        "Parsed document %s: root has %d children",
        document_id,
        len(root.children),
    )
    return root
