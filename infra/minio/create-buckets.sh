#!/usr/bin/env bash
set -euo pipefail

MINIO_HOST="${MINIO_ENDPOINT:-localhost:9000}"
MINIO_USER="${MINIO_ROOT_USER:-minioadmin}"
MINIO_PASS="${MINIO_ROOT_PASSWORD:-minioadmin}"
BUCKET="${MINIO_BUCKET:-legal-documents}"

echo "Waiting for MinIO to be ready..."
until mc alias set local "http://${MINIO_HOST}" "${MINIO_USER}" "${MINIO_PASS}" 2>/dev/null; do
  sleep 2
done

echo "Creating bucket: ${BUCKET}"
mc mb --ignore-existing "local/${BUCKET}"

echo "Bucket '${BUCKET}' is ready."
