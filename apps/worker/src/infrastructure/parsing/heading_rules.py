"""Regex patterns and hierarchy rules for legal heading detection.

These patterns target the structure of the U.S. Code of Federal Regulations
(CFR) but are general enough for similar legal documents.
"""

from __future__ import annotations

import re
from enum import Enum


class HeadingLevel(str, Enum):
    """Enumeration of structural levels in a legal document."""

    ROOT = "ROOT"
    TITLE = "TITLE"
    SUBTITLE = "SUBTITLE"
    CHAPTER = "CHAPTER"
    SUBCHAPTER = "SUBCHAPTER"
    PART = "PART"
    SUBPART = "SUBPART"
    APPENDIX = "APPENDIX"
    SECTION = "SECTION"
    PARAGRAPH = "PARAGRAPH"
    RESERVED = "RESERVED"
    AUTHORITY = "AUTHORITY"
    SOURCE = "SOURCE"
    BODY = "BODY"


# ── Regex patterns for heading classification ──────────────────────────

TITLE_RE = re.compile(r"^\s*TITLE\s+(\d+)\s*[—\-–:\.]\s*(.+)", re.IGNORECASE)
SUBTITLE_RE = re.compile(r"^\s*SUBTITLE\s+([A-Z])\s*[—\-–:\.]\s*(.+)", re.IGNORECASE)
CHAPTER_RE = re.compile(
    r"^\s*CHAPTER\s+([IVXLCDM]+|\d+)\s*[—\-–:\.]\s*(.+)", re.IGNORECASE
)
SUBCHAPTER_RE = re.compile(
    r"^\s*SUBCHAPTER\s+([A-Z])\s*[—\-–:\.]\s*(.+)", re.IGNORECASE
)
PART_RE = re.compile(r"^\s*PART\s+(\d+)\s*[—\-–:\.]\s*(.+)", re.IGNORECASE)
SUBPART_RE = re.compile(r"^\s*SUBPART\s+([A-Z])\s*[—\-–:\.]\s*(.+)", re.IGNORECASE)
APPENDIX_RE = re.compile(
    r"^\s*APPENDIX\s+([A-Z0-9]+)\s+(?:TO\s+PART\s+\d+\s*[—\-–:\.]\s*)?(.+)",
    re.IGNORECASE,
)
SECTION_RE = re.compile(r"^\s*§\s*(\d+(?:\.\d+)*)\s+(.+)")
PARAGRAPH_RE = re.compile(r"^\s*\(([a-z]|\d+|[ivxlcdm]+)\)\s+")
RESERVED_RE = re.compile(r"^\s*(?:§\s*\d+(?:\.\d+)*)?\s*\[RESERVED\]", re.IGNORECASE)

# ── Metadata / running-header patterns ─────────────────────────────────

AUTHORITY_RE = re.compile(r"^\s*AUTHORITY:", re.IGNORECASE)
SOURCE_RE = re.compile(r"^\s*SOURCE:", re.IGNORECASE)

CFR_HEADER_RE = re.compile(
    r"^\s*\d+\s+CFR\s+Ch\.\s+[IVXLCDM]+\s*\(.*?Edition\)",
    re.IGNORECASE,
)

# Running section references at top of pages, e.g. "§ 2.3" standalone
RUNNING_SECTION_RE = re.compile(r"^\s*§\s*\d+(?:\.\d+)*\s*$")

# Agency name running header, e.g. "Admin. Comm. of the Federal Register § 3.3"
RUNNING_AGENCY_RE = re.compile(r"^.{10,80}§\s*\d+(?:\.\d+)*\s*$")

# Page number at start or end of page text
PAGE_NUMBER_RE = re.compile(r"^\s*\d{1,5}\s*$")

# ── Table of Contents detection ────────────────────────────────────────

TOC_LINE_RE = re.compile(r"^\s*(?:§?\s*\d+(?:\.\d+)*)\s{2,}.+\s{2,}\d+\s*$")
TOC_HEADER_RE = re.compile(r"^\s*(?:TABLE\s+OF\s+CONTENTS|CONTENTS)\s*$", re.IGNORECASE)

# ── Heading hierarchy (lower number = higher in tree) ──────────────────

HEADING_HIERARCHY: dict[str, int] = {
    HeadingLevel.ROOT: 0,
    HeadingLevel.TITLE: 1,
    HeadingLevel.SUBTITLE: 2,
    HeadingLevel.CHAPTER: 3,
    HeadingLevel.SUBCHAPTER: 4,
    HeadingLevel.PART: 5,
    HeadingLevel.SUBPART: 6,
    HeadingLevel.APPENDIX: 7,
    HeadingLevel.SECTION: 8,
    HeadingLevel.AUTHORITY: 9,
    HeadingLevel.SOURCE: 9,
    HeadingLevel.PARAGRAPH: 10,
    HeadingLevel.RESERVED: 8,
    HeadingLevel.BODY: 11,
}
