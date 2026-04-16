#!/usr/bin/env bash
set -euo pipefail

INPUT="$(cat)"
FILE_PATH="$(printf '%s' "$INPUT" | jq -r '.tool_input.file_path // empty')"

if [[ -z "${FILE_PATH}" || ! -f "${FILE_PATH}" ]]; then
  exit 0
fi

content="$(cat "${FILE_PATH}")"

warn() {
  echo "Architecture warning in ${FILE_PATH}: $1" >&2
  exit 1
}

# API container should not contain PDF parsing, chunking, embedding, or indexing internals.
if [[ "${FILE_PATH}" == apps/api/* ]]; then
  if grep -Eiq '\b(fitz|pymupdf|pypdf)\b' <<<"${content}"; then
    warn "API files should not import PDF parsing libraries. Keep parsing in apps/worker."
  fi

  if grep -Eiq '\b(generate_embeddings|chunk_legal_sections|build_legal_structure|index_chunks)\b' <<<"${content}"; then
    warn "API files should not implement worker ingestion steps. Keep ingestion/chunking/embeddings/indexing in apps/worker."
  fi
fi

# Worker container should not become an HTTP API.
if [[ "${FILE_PATH}" == apps/worker/* ]]; then
  if grep -Eiq '\bFastAPI\b|\bAPIRouter\b|\bRequest\b|\bResponse\b|\buvicorn\b' <<<"${content}"; then
    warn "Worker files should not implement HTTP endpoints. Keep endpoints in apps/api."
  fi
fi

# Frontend container should call the API, not import Python internals.
if [[ "${FILE_PATH}" == apps/web/* ]]; then
  if grep -Eiq 'apps/api|apps/worker|nextlex_shared' <<<"${content}"; then
    warn "Frontend should consume the backend through HTTP, not import backend internals directly."
  fi
fi

exit 0