#!/usr/bin/env bash
set -euo pipefail

INPUT="$(cat)"
FILE_PATH="$(printf '%s' "$INPUT" | jq -r '.tool_input.file_path // empty')"

if [[ -z "${FILE_PATH}" || ! -f "${FILE_PATH}" ]]; then
  exit 0
fi

case "${FILE_PATH}" in
  *.py)
    if command -v python3 >/dev/null 2>&1; then
      python3 -m py_compile "${FILE_PATH}"
    fi
    ;;
  apps/web/*.ts|apps/web/*.tsx|apps/web/**/*.ts|apps/web/**/*.tsx)
    if command -v npm >/dev/null 2>&1 && [[ -f apps/web/package.json ]]; then
      (cd apps/web && npm exec tsc --noEmit) >/dev/null
    fi
    ;;
esac

exit 0