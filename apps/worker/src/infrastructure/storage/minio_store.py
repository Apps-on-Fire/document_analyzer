"""ObjectStore implementation backed by MinIO."""

from __future__ import annotations

import logging

from minio import Minio

from src.domain.ports.object_store import ObjectStore

logger = logging.getLogger(__name__)


class MinIOStore(ObjectStore):
    """Object storage adapter for MinIO / S3-compatible backends."""

    def __init__(
        self,
        endpoint: str,
        access_key: str,
        secret_key: str,
        *,
        is_secure: bool = False,
    ) -> None:
        """Initialise the MinIO client.

        Args:
            endpoint: MinIO server endpoint (host:port).
            access_key: Access key for authentication.
            secret_key: Secret key for authentication.
            is_secure: Whether to use TLS.
        """
        self._client = Minio(
            endpoint,
            access_key=access_key,
            secret_key=secret_key,
            secure=is_secure,
        )

    def upload(self, bucket: str, object_name: str, file_path: str) -> str:
        """Upload a local file to MinIO.

        Creates the bucket if it does not already exist.

        Args:
            bucket: Target bucket name.
            object_name: Key within the bucket.
            file_path: Local path of the file to upload.

        Returns:
            The full object path as ``bucket/object_name``.
        """
        if not self._client.bucket_exists(bucket):
            self._client.make_bucket(bucket)
            logger.info("Created bucket %s", bucket)

        self._client.fput_object(bucket, object_name, file_path)
        full_path = f"{bucket}/{object_name}"
        logger.info("Uploaded %s to %s", file_path, full_path)
        return full_path

    def download(self, bucket: str, object_name: str, dest_path: str) -> str:
        """Download an object from MinIO to a local file.

        Args:
            bucket: Source bucket name.
            object_name: Key within the bucket.
            dest_path: Local path to write the downloaded file.

        Returns:
            The local destination path.
        """
        self._client.fget_object(bucket, object_name, dest_path)
        logger.info("Downloaded %s/%s to %s", bucket, object_name, dest_path)
        return dest_path

    def exists(self, bucket: str, object_name: str) -> bool:
        """Check whether an object exists in MinIO.

        Args:
            bucket: Bucket name.
            object_name: Key within the bucket.

        Returns:
            True if the object exists, False otherwise.
        """
        try:
            self._client.stat_object(bucket, object_name)
            return True
        except Exception:  # noqa: BLE001
            return False
