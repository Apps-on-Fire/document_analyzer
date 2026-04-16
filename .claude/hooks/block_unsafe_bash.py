#!/usr/bin/env python3
import json
import re
import sys


UNSAFE_PATTERNS = [
    (r"\|\|\s*true\b", "Do not hide command failures with `|| true`."),
    (r";\s*true\b", "Do not append `; true` to ignore failures."),
    (r"\bset\s+\+e\b", "Do not disable fail-fast shell behavior with `set +e`."),
    (r"2>\s*/dev/null", "Do not discard stderr while debugging or validating."),
    (r">\s*/dev/null\s+2>&1", "Do not discard both stdout and stderr for validation commands."),
]

STRICT_COMMAND_HINTS = [
    "pytest",
    "python -m pytest",
    "ruff",
    "mypy",
    "npm test",
    "go test",
]


def deny(reason: str) -> None:
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason
        }
    }))


def main() -> int:
    payload = json.load(sys.stdin)
    tool_input = payload.get("tool_input", {})
    command = tool_input.get("command", "")

    for pattern, reason in UNSAFE_PATTERNS:
        if re.search(pattern, command):
            deny(reason)
            return 0

    lowered = command.lower()
    if any(hint in lowered for hint in STRICT_COMMAND_HINTS):
        if "||" in command or ">/dev/null" in command or "2>/dev/null" in command:
            deny("Validation commands must fail loudly. Fix the root cause instead of suppressing output or exit status.")
            return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())