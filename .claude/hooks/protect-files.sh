#!/usr/bin/env bash
set -euo pipefail

INPUT="$(cat)"
FILE_PATH="$(printf '%s' "$INPUT" | jq -r '.tool_input.file_path // empty')"

if [[ -z "${FILE_PATH}" ]]; then
  exit 0
fi

# Files and paths Claude should not edit automatically in this repo.
PROTECTED_PATTERNS=(
  ".env"
  ".env."
  ".git/"
  "package-lock.json"
  "pnpm-lock.yaml"
  "yarn.lock"
  "poetry.lock"
  "Pipfile.lock"
  "data/sample_docs/"
)

for pattern in "${PROTECTED_PATTERNS[@]}"; do
  if [[ "$FILE_PATH" == *"$pattern"* ]]; then
    echo "Blocked: $FILE_PATH matches protected pattern '$pattern'" >&2
    exit 2
  fi
done

exit 0