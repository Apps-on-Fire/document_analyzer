#!/usr/bin/env python3
import json
import sys


IMPORTANT_COMMAND_MARKERS = (
    "pytest",
    "python -m pytest",
    "ruff",
    "mypy",
    "npm test",
    "go test",
    "uv run pytest",
)


def main() -> int:
    payload = json.load(sys.stdin)
    tool_name = payload.get("tool_name", "")
    tool_input = payload.get("tool_input", {})
    error = payload.get("error", "")

    additional_context = None

    if tool_name == "Bash":
        command = tool_input.get("command", "").lower()
        if any(marker in command for marker in IMPORTANT_COMMAND_MARKERS):
            additional_context = (
                f"A verification command failed: {error}. "
                "Do not bypass this with `|| true`, `set +e`, or redirected stderr. "
                "Either fix the root cause or explain precisely what blocks progress."
            )
    else:
        additional_context = (
            f"A tool failed: {error}. "
            "Do not continue as if the operation succeeded. Re-check assumptions, inspect the failure, and repair the cause."
        )

    if additional_context:
        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": "PostToolUseFailure",
                "additionalContext": additional_context
            }
        }))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())