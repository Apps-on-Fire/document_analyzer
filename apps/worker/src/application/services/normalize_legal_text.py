"""Text normalisation utilities for legal documents.

Provides functions to strip running headers, merge wrapped lines,
repair hyphenation, and apply all normalisations in sequence.
"""

from __future__ import annotations

import re

from src.domain.ports.text_extractor import PageBlock
from src.infrastructure.parsing.heading_rules import CFR_HEADER_RE, PAGE_NUMBER_RE

_HYPHEN_BREAK_RE = re.compile(r"(\w)-\n\s*(\w)")
_PARAGRAPH_MARKER_RE = re.compile(r"^\s*\([a-z0-9ivxlcdm]+\)\s")


def remove_running_headers(pages: list[PageBlock]) -> list[PageBlock]:
    """Remove CFR edition headers and standalone page numbers.

    Args:
        pages: Raw page blocks from the extractor.

    Returns:
        Page blocks with running headers and page numbers stripped.
    """
    cleaned: list[PageBlock] = []
    for page in pages:
        lines = page.text.split("\n")
        kept = [
            line
            for line in lines
            if not CFR_HEADER_RE.match(line.strip())
            and not PAGE_NUMBER_RE.match(line.strip())
        ]
        cleaned.append(
            PageBlock(
                page_number=page.page_number,
                text="\n".join(kept),
                is_header=page.is_header,
                is_footer=page.is_footer,
            )
        )
    return cleaned


def merge_wrapped_lines(text: str) -> str:
    """Merge lines that are continuations of the previous line.

    Lines are merged when the previous line lacks terminal punctuation
    and the current line begins with a lowercase letter and is not a
    paragraph marker.

    Args:
        text: Multi-line text block.

    Returns:
        Text with wrapped lines merged.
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


def repair_hyphenation(text: str) -> str:
    """Rejoin words broken across lines by a trailing hyphen.

    Args:
        text: Text potentially containing hyphen-broken words.

    Returns:
        Text with hyphenation artefacts repaired.
    """
    return _HYPHEN_BREAK_RE.sub(r"\1\2", text)


def normalize_page_text(pages: list[PageBlock]) -> list[PageBlock]:
    """Apply all normalisation steps to a list of page blocks.

    Steps applied in order:
    1. Remove running headers and page numbers.
    2. Repair hyphenation within each page.
    3. Merge wrapped lines within each page.

    Args:
        pages: Raw page blocks from the extractor.

    Returns:
        Fully normalised page blocks.
    """
    pages = remove_running_headers(pages)
    normalised: list[PageBlock] = []
    for page in pages:
        text = repair_hyphenation(page.text)
        text = merge_wrapped_lines(text)
        normalised.append(
            PageBlock(
                page_number=page.page_number,
                text=text,
                is_header=page.is_header,
                is_footer=page.is_footer,
            )
        )
    return normalised
