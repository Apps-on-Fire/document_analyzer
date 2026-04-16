"""Document upload endpoint.

Accepts PDF files via multipart form upload with a required title number,
validates uniqueness, uploads the file to MinIO, and dispatches an
ingestion job to the worker via Redis queue.
"""

import json
import logging
import os
import tempfile
import uuid

import redis
from elasticsearch import Elasticsearch
from fastapi import (
    APIRouter,
    File,
    Form,
    HTTPException,
    UploadFile,
)
from minio import Minio
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1", tags=["upload"])

logger = logging.getLogger(__name__)

_INDEX_NAME = "legal_chunks"
_REDIS_QUEUE_KEY = "nextlex:worker:jobs"
_MINIO_BUCKET = "legal-documents"


class UploadResponse(BaseModel):
    """Response returned after a document upload is accepted."""

    document_id: str
    filename: str
    title_number: int
    status: str
    message: str


def _get_dsn() -> str:
    """Read the PostgreSQL DSN from environment."""
    return os.environ.get(
        "POSTGRES_DSN",
        "postgresql://nextlex:nextlex@localhost:5434/nextlex",
    )


def _get_minio_client() -> Minio:
    """Create a MinIO client from environment variables."""
    endpoint = os.environ.get("MINIO_ENDPOINT", "localhost:9000")
    access_key = os.environ.get("MINIO_ACCESS_KEY", "minioadmin")
    secret_key = os.environ.get("MINIO_SECRET_KEY", "minioadmin")
    return Minio(endpoint, access_key=access_key, secret_key=secret_key, secure=False)


def _get_redis_client() -> redis.Redis:
    """Create a Redis client from environment variables."""
    redis_url = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
    return redis.from_url(redis_url)


def _title_number_exists(title_number: int) -> bool:
    """Check if a title_number already has chunks in Elasticsearch.

    Returns:
        True if at least one chunk with this title_number exists.
    """
    es_url = os.environ.get("ELASTICSEARCH_URL", "http://localhost:9200")
    es = Elasticsearch(es_url)

    try:
        if not es.indices.exists(index=_INDEX_NAME):
            return False
        result = es.count(
            index=_INDEX_NAME,
            body={"query": {"term": {"title_number": title_number}}},
        )
        return result["count"] > 0
    except Exception as exc:
        logger.warning("Could not check title_number uniqueness: %s", exc)
        return False


def _validate_upload(file: UploadFile, title_number: int) -> None:
    """Validate the uploaded file and title number.

    Raises:
        HTTPException: If validation fails.
    """
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    if title_number < 1:
        raise HTTPException(
            status_code=400,
            detail="Title number must be a positive integer.",
        )

    if _title_number_exists(title_number):
        raise HTTPException(
            status_code=409,
            detail=(
                f"Title number {title_number} already exists. "
                "Each title number must be unique. "
                "Please choose a different number or delete the existing document first."
            ),
        )


def _upload_to_minio(file_path: str, object_key: str) -> None:
    """Upload a local file to MinIO.

    Args:
        file_path: Local filesystem path to the file.
        object_key: The object key in MinIO.
    """
    client = _get_minio_client()
    if not client.bucket_exists(_MINIO_BUCKET):
        client.make_bucket(_MINIO_BUCKET)
    client.fput_object(_MINIO_BUCKET, object_key, file_path)
    logger.info("Uploaded %s to MinIO as %s/%s", file_path, _MINIO_BUCKET, object_key)


def _enqueue_ingestion_job(
    document_id: str, object_key: str, title_number: int
) -> None:
    """Publish an ingestion job to the Redis worker queue.

    Args:
        document_id: The document's unique identifier.
        object_key: MinIO object key where the PDF is stored.
        title_number: CFR title number.
    """
    job = {
        "pdf_path": object_key,
        "title_year": 2025,
        "title_number": title_number,
        "document_id": document_id,
    }
    client = _get_redis_client()
    client.rpush(_REDIS_QUEUE_KEY, json.dumps(job))
    logger.info("Enqueued ingestion job for document %s", document_id)


def _register_document(doc_id: str, filename: str, title_number: int) -> None:
    """Register the document in PostgreSQL as processing."""
    try:
        from src.infrastructure.db.postgres import register_document

        register_document(
            _get_dsn(), doc_id, filename, 2025, title_number, "processing"
        )
    except Exception as exc:
        logger.warning("Could not register document in DB: %s", exc)


@router.post("/upload", response_model=UploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    title_number: int = Form(...),
) -> UploadResponse:
    """Upload a PDF document for ingestion with a unique title number."""
    _validate_upload(file, title_number)
    doc_id = str(uuid.uuid4())

    # Save to a temp file, upload to MinIO, then clean up
    temp_dir = tempfile.mkdtemp(prefix="nextlex_upload_")
    temp_path = os.path.join(temp_dir, file.filename)
    file_content = await file.read()
    with open(temp_path, "wb") as fh:
        fh.write(file_content)
    logger.info(
        "Saved %s (%d bytes) to %s", file.filename, len(file_content), temp_path
    )

    object_key = f"uploads/{doc_id}/{file.filename}"
    try:
        _upload_to_minio(temp_path, object_key)
    finally:
        os.unlink(temp_path)
        os.rmdir(temp_dir)

    _register_document(doc_id, file.filename, title_number)
    _enqueue_ingestion_job(doc_id, object_key, title_number)

    return UploadResponse(
        document_id=doc_id,
        filename=file.filename,
        title_number=title_number,
        status="processing",
        message=f"Document uploaded as Title {title_number}. Ingestion started.",
    )
