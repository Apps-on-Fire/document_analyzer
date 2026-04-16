"""ChunkIndex implementation for Elasticsearch bulk indexing."""

from __future__ import annotations

import logging

from elasticsearch import Elasticsearch
from elasticsearch.helpers import bulk

from src.domain.models.chunk import Chunk
from src.domain.ports.chunk_index import ChunkIndex

logger = logging.getLogger(__name__)


def _chunk_to_doc(chunk: Chunk) -> dict:
    """Convert a Chunk to an Elasticsearch document dict."""
    return {
        "chunk_id": chunk.chunk_id,
        "parent_section_id": chunk.parent_section_id,
        "text": chunk.text,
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
        "embedding_model": chunk.embedding_model,
        "parser_version": chunk.parser_version,
        "embedding": chunk.embedding,
    }


class ElasticsearchChunkIndex(ChunkIndex):
    """Index and manage chunks in Elasticsearch."""

    def __init__(self, hosts: list[str], **kwargs: str) -> None:
        """Initialise the Elasticsearch client.

        Args:
            hosts: List of Elasticsearch host URLs.
            **kwargs: Additional keyword arguments passed to the client.
        """
        self._client = Elasticsearch(hosts=hosts, **kwargs)

    def index_chunks(self, chunks: list[Chunk], index_name: str) -> int:
        """Bulk-index a list of chunks.

        Args:
            chunks: Chunks with embeddings to index.
            index_name: Target Elasticsearch index.

        Returns:
            Number of successfully indexed chunks.
        """
        actions = [
            {
                "_index": index_name,
                "_id": chunk.chunk_id,
                "_source": _chunk_to_doc(chunk),
            }
            for chunk in chunks
        ]
        success_count, errors = bulk(self._client, actions, raise_on_error=False)
        if errors:
            logger.warning("Elasticsearch bulk indexing had %d errors", len(errors))
        logger.info("Indexed %d chunks into %s", success_count, index_name)
        return success_count

    def delete_by_document(self, document_id: str, index_name: str) -> int:
        """Delete all chunks for a given document.

        Args:
            document_id: The document whose chunks to remove.
            index_name: Target Elasticsearch index.

        Returns:
            Number of deleted chunks.
        """
        response = self._client.delete_by_query(
            index=index_name,
            body={"query": {"term": {"document_id": document_id}}},
        )
        deleted = response.get("deleted", 0)
        logger.info(
            "Deleted %d chunks for document %s from %s",
            deleted,
            document_id,
            index_name,
        )
        return deleted
