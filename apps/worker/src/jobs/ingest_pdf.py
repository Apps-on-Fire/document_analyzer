"""Main ingestion pipeline for legal PDF documents.

Orchestrates the full flow: load PDF, extract, normalise, parse,
chunk, embed, index, and persist status.
"""

from __future__ import annotations

import logging
import uuid

from llama_index.core.schema import TextNode

from src.application.services.build_legal_structure import (
    build_legal_structure,
)
from src.application.services.chunk_legal_sections import chunk_sections
from src.application.services.extract_pdf_blocks import extract_pdf_blocks
from src.application.services.generate_embeddings import generate_embeddings
from src.application.services.index_chunks import index_chunks
from src.application.services.normalize_legal_text import normalize_page_text
from src.application.services.persist_ingestion_status import (
    mark_completed,
    mark_failed,
    mark_processing,
)
from src.domain.models.chunk import Chunk
from src.domain.ports.chunk_index import ChunkIndex
from src.domain.ports.document_registry import DocumentRegistry
from src.domain.ports.embedder import Embedder

logger = logging.getLogger(__name__)

PARSER_VERSION = "1.0.0"


def _chunks_to_llama_nodes(chunks: list[Chunk]) -> list[TextNode]:
    """Convert internal Chunk objects to LlamaIndex TextNode instances."""
    nodes: list[TextNode] = []
    for chunk in chunks:
        node = TextNode(
            text=chunk.text,
            id_=chunk.chunk_id,
            metadata={
                "document_id": chunk.document_id,
                "source_filename": chunk.source_filename,
                "title_year": chunk.title_year,
                "title_number": chunk.title_number,
                "part": chunk.part,
                "subpart": chunk.subpart,
                "section": chunk.section,
                "appendix": chunk.appendix,
                "page_start": chunk.page_start,
                "page_end": chunk.page_end,
                "citation_label": chunk.citation_label,
                "parser_version": chunk.parser_version,
            },
        )
        if chunk.embedding is not None:
            node.embedding = chunk.embedding
        nodes.append(node)
    return nodes


def _run_pipeline(
    pdf_path: str,
    document_id: str,
    title_year: int,
    title_number: int,
    source_filename: str,
    embedder: Embedder,
    chunk_index: ChunkIndex,
) -> int:
    """Execute the core ingestion steps and return the chunk count."""
    pages = extract_pdf_blocks(pdf_path)
    normalised_pages = normalize_page_text(pages)
    root = build_legal_structure(normalised_pages, document_id)
    chunks = chunk_sections(
        root,
        document_id,
        source_filename,
        title_year,
        title_number,
        embedding_model=embedder.model_name(),
    )
    if not chunks:
        logger.warning("No chunks produced for document %s", document_id)
        return 0

    generate_embeddings(chunks, embedder)

    # Convert to LlamaIndex nodes for interoperability
    llama_nodes = _chunks_to_llama_nodes(chunks)
    logger.info(
        "Created %d LlamaIndex TextNodes for document %s",
        len(llama_nodes),
        document_id,
    )

    indexed = index_chunks(chunks, chunk_index)
    return indexed


def ingest_pdf(
    pdf_path: str,
    title_year: int,
    title_number: int,
    embedder: Embedder,
    chunk_index: ChunkIndex,
    registry: DocumentRegistry | None = None,
    document_id: str | None = None,
) -> str:
    """Run the full PDF ingestion pipeline.

    Args:
        pdf_path: Local filesystem path to the PDF.
        title_year: CFR title year.
        title_number: CFR title number.
        embedder: Embedder port for generating vectors.
        chunk_index: ChunkIndex port for search indexing.
        registry: Optional DocumentRegistry for status tracking.
        document_id: Optional pre-assigned document ID.

    Returns:
        The document_id of the ingested document.
    """
    doc_id = document_id or str(uuid.uuid4())
    source_filename = pdf_path.rsplit("/", maxsplit=1)[-1]

    if registry:
        mark_processing(doc_id, registry)

    try:
        indexed = _run_pipeline(
            pdf_path,
            doc_id,
            title_year,
            title_number,
            source_filename,
            embedder,
            chunk_index,
        )
        logger.info(
            "Ingestion complete for %s: %d chunks indexed",
            doc_id,
            indexed,
        )
        if registry:
            mark_completed(doc_id, registry)
    except Exception as exc:
        logger.exception("Ingestion failed for document %s", doc_id)
        if registry:
            mark_failed(doc_id, registry, reason=str(exc))
        raise

    return doc_id
