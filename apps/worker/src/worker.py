"""Worker entry point for the legal document analysis system.

Supports two modes:
- CLI: ``python -m src.worker ingest <pdf_path> --title-year 2025 --title-number 1``
- Queue: ``python -m src.worker listen`` to consume jobs from Redis.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import tempfile

from dotenv import load_dotenv

import psycopg2
import redis
from minio import Minio

load_dotenv()

from src.infrastructure.embeddings.openai_embedder import OpenAIEmbedder
from src.infrastructure.search.elasticsearch_chunk_index import (
    ElasticsearchChunkIndex,
)
from src.jobs.ingest_pdf import ingest_pdf

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

PARSER_VERSION = "1.0.0"
REDIS_QUEUE_KEY = "nextlex:worker:jobs"
_MINIO_BUCKET = "legal-documents"


def _build_embedder() -> OpenAIEmbedder:
    """Create an OpenAI embedder from environment variables."""
    api_key = os.environ.get("OPENAI_API_KEY", "")
    model = os.environ.get("EMBEDDING_MODEL", "text-embedding-3-small")
    return OpenAIEmbedder(api_key=api_key, embedding_model=model)


def _build_chunk_index() -> ElasticsearchChunkIndex:
    """Create an Elasticsearch chunk index from environment variables."""
    hosts = os.environ.get("ELASTICSEARCH_HOSTS", "http://localhost:9200")
    return ElasticsearchChunkIndex(hosts=hosts.split(","))


def _get_minio_client() -> Minio:
    """Create a MinIO client from environment variables."""
    endpoint = os.environ.get("MINIO_ENDPOINT", "localhost:9000")
    access_key = os.environ.get("MINIO_ACCESS_KEY", "minioadmin")
    secret_key = os.environ.get("MINIO_SECRET_KEY", "minioadmin")
    return Minio(endpoint, access_key=access_key, secret_key=secret_key, secure=False)


def _download_from_minio(object_key: str) -> str:
    """Download a PDF from MinIO to a local temp file.

    Args:
        object_key: The object key in MinIO.

    Returns:
        Local filesystem path to the downloaded file.
    """
    client = _get_minio_client()
    filename = object_key.rsplit("/", maxsplit=1)[-1]
    temp_dir = tempfile.mkdtemp(prefix="nextlex_worker_")
    local_path = os.path.join(temp_dir, filename)
    client.fget_object(_MINIO_BUCKET, object_key, local_path)
    logger.info("Downloaded %s/%s to %s", _MINIO_BUCKET, object_key, local_path)
    return local_path


def _update_document_status(
    document_id: str, status: str, error_message: str | None = None
) -> None:
    """Update document status in the PostgreSQL documents table.

    Args:
        document_id: The document to update.
        status: New status value.
        error_message: Optional error description when status is 'failed'.
    """
    dsn = os.environ.get(
        "POSTGRES_DSN", "postgresql://nextlex:nextlex@localhost:5434/nextlex"
    )
    try:
        conn = psycopg2.connect(dsn)
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE documents SET status = %s, error_message = %s, "
                    "updated_at = now() WHERE document_id = %s",
                    (status, error_message, document_id),
                )
            conn.commit()
            logger.info("Updated document %s status to %s", document_id, status)
        finally:
            conn.close()
    except Exception as exc:
        logger.warning("Could not update document status: %s", exc)


def _run_ingest(args: argparse.Namespace) -> None:
    """Execute the ingest command from CLI arguments."""
    embedder = _build_embedder()
    chunk_index = _build_chunk_index()

    doc_id = ingest_pdf(
        pdf_path=args.pdf_path,
        title_year=args.title_year,
        title_number=args.title_number,
        embedder=embedder,
        chunk_index=chunk_index,
    )
    logger.info("Ingestion complete. Document ID: %s", doc_id)


def _process_queue_message(message: str) -> None:
    """Parse and execute a single job from the Redis queue."""
    job = json.loads(message)
    object_key = job["pdf_path"]
    title_year = job["title_year"]
    title_number = job["title_number"]
    document_id = job.get("document_id")

    local_path = _download_from_minio(object_key)

    try:
        embedder = _build_embedder()
        chunk_index = _build_chunk_index()

        ingest_pdf(
            pdf_path=local_path,
            title_year=title_year,
            title_number=title_number,
            embedder=embedder,
            chunk_index=chunk_index,
            document_id=document_id,
        )

        if document_id:
            _update_document_status(document_id, "completed")
        logger.info("Ingestion complete for document %s", document_id)
    except Exception as exc:
        if document_id:
            _update_document_status(document_id, "failed", error_message=str(exc))
        raise
    finally:
        # Clean up local temp file
        try:
            os.unlink(local_path)
            os.rmdir(os.path.dirname(local_path))
        except OSError:
            pass


def _run_listen() -> None:
    """Listen for jobs on the Redis queue and process them."""
    redis_url = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
    client = redis.from_url(redis_url)
    logger.info("Listening for jobs on %s (queue: %s)", redis_url, REDIS_QUEUE_KEY)

    while True:
        # BLPOP blocks until a message is available
        result = client.blpop(REDIS_QUEUE_KEY, timeout=0)
        if result is None:
            continue
        _, message_bytes = result
        message = message_bytes.decode("utf-8")
        logger.info("Received job from queue")
        try:
            _process_queue_message(message)
        except Exception:
            logger.exception("Job failed")


def _build_arg_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser."""
    top_parser = argparse.ArgumentParser(
        description="NextLex Worker - Legal document ingestion",
    )
    subparsers = top_parser.add_subparsers(dest="command", required=True)

    ingest_parser = subparsers.add_parser(
        "ingest",
        help="Ingest a single PDF",
    )
    ingest_parser.add_argument("pdf_path", help="Path to the PDF file")
    ingest_parser.add_argument(
        "--title-year",
        type=int,
        required=True,
        help="CFR title year",
    )
    ingest_parser.add_argument(
        "--title-number",
        type=int,
        required=True,
        help="CFR title number",
    )

    subparsers.add_parser("listen", help="Listen for jobs on Redis queue")

    return top_parser


def main() -> int:
    """Entry point for the worker CLI."""
    parser = _build_arg_parser()
    args = parser.parse_args()

    if args.command == "ingest":
        _run_ingest(args)
    elif args.command == "listen":
        _run_listen()
    else:
        parser.print_help()
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
