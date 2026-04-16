"""Elasticsearch-based implementation of the Retriever port.

Provides BM25 lexical search, dense vector search, and exact citation
lookup, combined via hybrid retrieval.
"""

import logging

import openai
from elasticsearch import Elasticsearch, NotFoundError

from src.domain.models.evidence import EvidenceChunk
from src.domain.models.query import LegalQuery
from src.domain.ports.retriever import Retriever

logger = logging.getLogger(__name__)

_INDEX_NAME = "legal_chunks"


def _build_metadata_filters(query: LegalQuery) -> list[dict]:
    """Build Elasticsearch filter clauses from query filters.

    Args:
        query: The legal query with optional title/part filters.

    Returns:
        A list of Elasticsearch term filter clauses.
    """
    filters: list[dict] = []
    if query.title_filter is not None:
        filters.append({"term": {"title_number": query.title_filter}})
    if query.part_filter is not None:
        filters.append({"term": {"part": query.part_filter}})
    return filters


def _hit_to_evidence(hit: dict) -> EvidenceChunk:
    """Convert an Elasticsearch hit to an EvidenceChunk.

    Args:
        hit: A single hit from the Elasticsearch response.

    Returns:
        An EvidenceChunk populated from the hit fields.
    """
    source = hit["_source"]
    return EvidenceChunk(
        chunk_id=source.get("chunk_id", hit["_id"]),
        citation_label=source.get("citation_label", ""),
        text=source.get("text", ""),
        parent_section_id=source.get("parent_section_id", ""),
        score=hit.get("_score", 0.0) or 0.0,
        metadata={k: v for k, v in source.items() if k not in ("text", "embedding")},
    )


class ElasticsearchRetriever(Retriever):
    """Hybrid retriever backed by Elasticsearch.

    Combines BM25 lexical search and dense vector similarity search,
    with optional exact citation lookup for section references.

    Args:
        es_client: An initialised Elasticsearch client.
        openai_api_key: API key for generating query embeddings.
        embedding_model: OpenAI embedding model identifier.
        embedding_dimensions: Dimensionality of the embeddings.
        index_name: Name of the Elasticsearch index.
    """

    def __init__(
        self,
        es_client: Elasticsearch,
        openai_api_key: str,
        embedding_model: str = "text-embedding-3-small",
        embedding_dimensions: int = 1536,
        index_name: str = _INDEX_NAME,
    ) -> None:
        self._es = es_client
        self._openai = openai.OpenAI(api_key=openai_api_key)
        self._embedding_model = embedding_model
        self._embedding_dimensions = embedding_dimensions
        self._index_name = index_name

    def _embed_query(self, text: str) -> list[float]:
        """Generate an embedding vector for the query text.

        Args:
            text: The text to embed.

        Returns:
            A list of floats representing the embedding vector.
        """
        response = self._openai.embeddings.create(
            model=self._embedding_model,
            input=text,
            dimensions=self._embedding_dimensions,
        )
        return response.data[0].embedding

    def bm25_search(
        self,
        query_text: str,
        filters: list[dict],
        size: int,
    ) -> list[EvidenceChunk]:
        """Run a BM25 lexical search.

        Args:
            query_text: The search query string.
            filters: Elasticsearch filter clauses.
            size: Maximum number of results.

        Returns:
            A list of evidence chunks ranked by BM25 score.
        """
        body: dict = {
            "query": {
                "bool": {
                    "must": [{"match": {"text": query_text}}],
                    "filter": filters,
                }
            },
            "size": size,
        }
        response = self._es.search(index=self._index_name, body=body)
        return [_hit_to_evidence(hit) for hit in response["hits"]["hits"]]

    def vector_search(
        self,
        query_embedding: list[float],
        filters: list[dict],
        size: int,
    ) -> list[EvidenceChunk]:
        """Run a dense vector similarity search using kNN.

        Args:
            query_embedding: The query embedding vector.
            filters: Elasticsearch filter clauses.
            size: Maximum number of results.

        Returns:
            A list of evidence chunks ranked by vector similarity.
        """
        body: dict = {
            "knn": {
                "field": "embedding",
                "query_vector": query_embedding,
                "k": size,
                "num_candidates": size * 5,
                "filter": {"bool": {"filter": filters}} if filters else None,
            },
            "size": size,
        }

        if body["knn"]["filter"] is None:
            del body["knn"]["filter"]

        response = self._es.search(index=self._index_name, body=body)
        return [_hit_to_evidence(hit) for hit in response["hits"]["hits"]]

    def citation_lookup(self, section_ref: str) -> list[EvidenceChunk]:
        """Look up chunks by exact section reference.

        Args:
            section_ref: A section reference string (e.g. "1.1").

        Returns:
            A list of evidence chunks matching the section reference.
        """
        body: dict = {
            "query": {
                "match_phrase": {"citation_label": section_ref},
            },
            "size": 5,
        }
        response = self._es.search(index=self._index_name, body=body)
        return [_hit_to_evidence(hit) for hit in response["hits"]["hits"]]

    def retrieve(self, query: LegalQuery) -> list[EvidenceChunk]:
        """Run hybrid retrieval combining BM25 and vector search.

        Args:
            query: The legal query to search for.

        Returns:
            Combined results from both search strategies.
            Returns an empty list if the index does not exist yet.
        """
        if not self._es.indices.exists(index=self._index_name):
            logger.warning(
                "Index '%s' does not exist yet — returning empty results",
                self._index_name,
            )
            return []

        filters = _build_metadata_filters(query)

        bm25_results = self.bm25_search(query.question, filters, query.top_k)

        query_embedding = self._embed_query(query.question)
        vector_results = self.vector_search(query_embedding, filters, query.top_k)

        combined = bm25_results + vector_results
        logger.info(
            "Hybrid retrieval: %d BM25 + %d vector results for query %s",
            len(bm25_results),
            len(vector_results),
            query.query_id,
        )
        return combined
