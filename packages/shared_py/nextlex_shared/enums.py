"""Domain enumerations used across NextLex services."""

from enum import Enum


class IngestionStatus(str, Enum):
    """Lifecycle status of a document ingestion job."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class AnswerStatus(str, Enum):
    """Outcome status returned by the QA pipeline."""

    SUCCESS = "success"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    AMBIGUOUS_QUESTION = "ambiguous_question"
    CONFLICTING_SOURCES = "conflicting_sources"


class HeadingLevel(str, Enum):
    """Structural heading levels found in CFR documents."""

    TITLE = "title"
    SUBTITLE = "subtitle"
    CHAPTER = "chapter"
    SUBCHAPTER = "subchapter"
    PART = "part"
    SUBPART = "subpart"
    APPENDIX = "appendix"
    SECTION = "section"
    PARAGRAPH = "paragraph"
    BODY = "body"
    RESERVED = "reserved"
    AUTHORITY = "authority"
    SOURCE = "source"
    TOC = "toc"
