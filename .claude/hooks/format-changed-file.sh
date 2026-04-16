#!/usr/bin/env bash
set -euo pipefail

INPUT="$(cat)"
FILE_PATH="$(printf '%s' "$INPUT" | jq -r '.tool_input.file_path // empty')"

if [[ -z "${FILE_PATH}" || ! -f "${FILE_PATH}" ]]; then
  exit 0
fi

case "${FILE_PATH}" in
  *.py)
    if command -v ruff >/dev/null 2>&1; then
      ruff format "${FILE_PATH}" >/dev/null 2>&1 || true
    elif command -v black >/dev/null 2>&1; then
      black -q "${FILE_PATH}" >/dev/null 2>&1 || true
    fi
    ;;
  *.ts|*.tsx|*.js|*.jsx|*.json|*.md|*.yml|*.yaml)
    if command -v npx >/dev/null 2>&1; then
      npx prettier --write "${FILE_PATH}" >/dev/null 2>&1 || true
    fi
    ;;
esac

exit 0