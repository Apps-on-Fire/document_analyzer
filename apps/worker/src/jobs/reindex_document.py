"""Re-indexing job for an already-parsed document.

Re-generates embeddings and re-indexes chunks without re-parsing
the source PDF.
"""

from __future__ import annotations

import logging

from src.application.services.build_legal_structure import (
    build_legal_structure,
)
from src.application.services.chunk_legal_sections import chunk_sections
from src.application.services.extract_pdf_blocks import extract_pdf_blocks
from src.application.services.generate_embeddings import generate_embeddings
from src.application.services.index_chunks import index_chunks
from src.application.services.normalize_legal_text import normalize_page_text
from src.domain.ports.chunk_index import ChunkIndex
from src.domain.ports.embedder import Embedder

logger = logging.getLogger(__name__)


def _rebuild_chunks(
    pdf_path: str,
    document_id: str,
    source_filename: str,
    title_year: int,
    title_number: int,
    embedder: Embedder,
) -> list:
    """Re-parse and re-chunk a document from its PDF."""
    pages = extract_pdf_blocks(pdf_path)
    normalised = normalize_page_text(pages)
    root = build_legal_structure(normalised, document_id)
    chunks = chunk_sections(
        root,
        document_id,
        source_filename,
        title_year,
        title_number,
        embedding_model=embedder.model_name(),
    )
    return chunks


def reindex_document(
    pdf_path: str,
    document_id: str,
    title_year: int,
    title_number: int,
    embedder: Embedder,
    chunk_index: ChunkIndex,
    index_name: str = "legal_chunks",
) -> int:
    """Re-embed and re-index an already-parsed document.

    Deletes existing chunks for the document, re-parses the PDF,
    generates fresh embeddings, and indexes the new chunks.

    Args:
        pdf_path: Local path to the source PDF.
        document_id: Identifier of the document to re-index.
        title_year: CFR title year.
        title_number: CFR title number.
        embedder: Embedder port for generating vectors.
        chunk_index: ChunkIndex port for search indexing.
        index_name: Target index name.

    Returns:
        Number of chunks successfully re-indexed.
    """
    source_filename = pdf_path.rsplit("/", maxsplit=1)[-1]

    deleted = chunk_index.delete_by_document(document_id, index_name)
    logger.info("Deleted %d old chunks for document %s", deleted, document_id)

    chunks = _rebuild_chunks(
        pdf_path,
        document_id,
        source_filename,
        title_year,
        title_number,
        embedder,
    )

    if not chunks:
        logger.warning("No chunks produced during re-index of %s", document_id)
        return 0

    generate_embeddings(chunks, embedder)
    indexed = index_chunks(chunks, chunk_index, index_name)
    logger.info(
        "Re-indexed document %s: %d chunks",
        document_id,
        indexed,
    )
    return indexed
