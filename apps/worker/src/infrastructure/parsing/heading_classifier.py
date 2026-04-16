"""Classify a line of text into a HeadingLevel with extracted metadata."""

from __future__ import annotations

import re

from src.infrastructure.parsing.heading_rules import (
    APPENDIX_RE,
    AUTHORITY_RE,
    CHAPTER_RE,
    HeadingLevel,
    PARAGRAPH_RE,
    PART_RE,
    RESERVED_RE,
    SECTION_RE,
    SOURCE_RE,
    SUBCHAPTER_RE,
    SUBPART_RE,
    SUBTITLE_RE,
    TITLE_RE,
)

_ClassifyResult = tuple[HeadingLevel, dict[str, str]]

# Ordered list of (regex, heading_level, group_name_pairs) for structural headings.
_STRUCTURAL_RULES: list[tuple[re.Pattern[str], HeadingLevel, list[tuple[str, int]]]] = [
    (TITLE_RE, HeadingLevel.TITLE, [("title_number", 1), ("title_name", 2)]),
    (SUBTITLE_RE, HeadingLevel.SUBTITLE, [("subtitle_label", 1), ("subtitle_name", 2)]),
    (CHAPTER_RE, HeadingLevel.CHAPTER, [("chapter_number", 1), ("chapter_name", 2)]),
    (
        SUBCHAPTER_RE,
        HeadingLevel.SUBCHAPTER,
        [("subchapter_label", 1), ("subchapter_name", 2)],
    ),
    (PART_RE, HeadingLevel.PART, [("part_number", 1), ("part_name", 2)]),
    (SUBPART_RE, HeadingLevel.SUBPART, [("subpart_label", 1), ("subpart_name", 2)]),
    (APPENDIX_RE, HeadingLevel.APPENDIX, [("appendix_label", 1), ("appendix_name", 2)]),
    (SECTION_RE, HeadingLevel.SECTION, [("section_number", 1), ("section_name", 2)]),
]


def _try_reserved(text: str) -> _ClassifyResult | None:
    """Match reserved section markers like [RESERVED]."""
    if RESERVED_RE.match(text):
        return HeadingLevel.RESERVED, {"reserved": "true"}
    return None


def _try_structural_heading(text: str) -> _ClassifyResult | None:
    """Match structural headings (title, part, section, etc.)."""
    for pattern, level, group_pairs in _STRUCTURAL_RULES:
        m = pattern.match(text)
        if m:
            metadata = {key: m.group(idx).strip() for key, idx in group_pairs}
            return level, metadata
    return None


def _try_metadata_block(text: str) -> _ClassifyResult | None:
    """Match AUTHORITY: and SOURCE: metadata blocks."""
    if AUTHORITY_RE.match(text):
        return HeadingLevel.AUTHORITY, {"authority_text": text}
    if SOURCE_RE.match(text):
        return HeadingLevel.SOURCE, {"source_text": text}
    return None


def _try_paragraph_marker(text: str) -> _ClassifyResult | None:
    """Match paragraph markers like (a), (1), (iv) -- treated as body text."""
    m = PARAGRAPH_RE.match(text)
    if m:
        return HeadingLevel.BODY, {"paragraph_marker": m.group(1)}
    return None


def classify_line(line: str) -> _ClassifyResult:
    """Classify a single text line into a heading level.

    Attempts to match the line against known legal heading patterns
    in order from highest to lowest structural level.

    Args:
        line: A single line of text from a legal document.

    Returns:
        A tuple of (HeadingLevel, metadata_dict) where metadata_dict
        contains extracted identifiers such as part_number, section_number,
        subpart_label, etc.
    """
    stripped = line.strip()
    if not stripped:
        return HeadingLevel.BODY, {}

    for matcher in (
        _try_reserved,
        _try_structural_heading,
        _try_metadata_block,
        _try_paragraph_marker,
    ):
        result = matcher(stripped)
        if result is not None:
            return result

    return HeadingLevel.BODY, {}
