"""Service for loading a source PDF from local filesystem or MinIO."""

from __future__ import annotations

import logging
import os
import tempfile

from src.domain.ports.object_store import ObjectStore

logger = logging.getLogger(__name__)


def load_from_local(pdf_path: str) -> str:
    """Validate and return a local PDF path.

    Args:
        pdf_path: Filesystem path to the PDF.

    Returns:
        The validated path.

    Raises:
        FileNotFoundError: If the path does not exist.
    """
    if not os.path.isfile(pdf_path):
        raise FileNotFoundError(f"PDF not found at {pdf_path}")
    logger.info("Using local PDF: %s", pdf_path)
    return pdf_path


def load_from_store(
    bucket: str,
    object_name: str,
    store: ObjectStore,
) -> str:
    """Download a PDF from the object store to a temporary file.

    Args:
        bucket: Object store bucket name.
        object_name: Key within the bucket.
        store: An ObjectStore port implementation.

    Returns:
        Local filesystem path of the downloaded temporary file.

    Raises:
        FileNotFoundError: If the object does not exist in the store.
    """
    if not store.exists(bucket, object_name):
        raise FileNotFoundError(f"Object {bucket}/{object_name} not found in store")

    suffix = ".pdf"
    dest = tempfile.NamedTemporaryFile(suffix=suffix, delete=False)
    dest.close()
    store.download(bucket, object_name, dest.name)
    logger.info("Downloaded %s/%s to %s", bucket, object_name, dest.name)
    return dest.name
