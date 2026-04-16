"""Port (abstract interface) for object storage operations."""

from abc import ABC, abstractmethod


class ObjectStore(ABC):
    """Abstract interface for blob/object storage (e.g. MinIO, S3)."""

    @abstractmethod
    def upload(self, bucket: str, object_name: str, file_path: str) -> str:
        """Upload a local file to the object store.

        Args:
            bucket: Target bucket name.
            object_name: Key/path within the bucket.
            file_path: Local filesystem path of the file to upload.

        Returns:
            The full object store path of the uploaded object.
        """
        ...

    @abstractmethod
    def download(self, bucket: str, object_name: str, dest_path: str) -> str:
        """Download an object to a local file.

        Args:
            bucket: Source bucket name.
            object_name: Key/path within the bucket.
            dest_path: Local filesystem path to write to.

        Returns:
            The local path where the file was saved.
        """
        ...

    @abstractmethod
    def exists(self, bucket: str, object_name: str) -> bool:
        """Check whether an object exists in the store.

        Args:
            bucket: Bucket name.
            object_name: Key/path within the bucket.

        Returns:
            True if the object exists, False otherwise.
        """
        ...
