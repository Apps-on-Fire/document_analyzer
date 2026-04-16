#!/usr/bin/env python3
import ast
import json
import os
import sys
from typing import List


CHECK_PREFIXES = ("app/", "worker/", "eval/")
CHECK_SUFFIX = ".py"


def load_payload() -> dict:
    return json.load(sys.stdin)


def is_production_python(path: str) -> bool:
    normalized = path.replace("\\", "/")
    return normalized.endswith(CHECK_SUFFIX) and normalized.startswith(CHECK_PREFIXES)


def is_name(node: ast.AST, name: str) -> bool:
    return isinstance(node, ast.Name) and node.id == name


def handler_is_generic(handler: ast.ExceptHandler) -> bool:
    if handler.type is None:
        return True
    if is_name(handler.type, "Exception"):
        return True
    if is_name(handler.type, "BaseException"):
        return True
    return False


def body_masks_error(body: List[ast.stmt]) -> bool:
    if not body:
        return True

    bad_stmt_types = (ast.Pass, ast.Continue)
    if any(isinstance(stmt, bad_stmt_types) for stmt in body):
        return True

    for stmt in body:
        if isinstance(stmt, ast.Return):
            # Returning a default-ish value from a generic except usually hides bugs.
            if stmt.value is None:
                return True
            if isinstance(stmt.value, ast.Constant) and stmt.value.value in (None, False, "", 0):
                return True
            if isinstance(stmt.value, (ast.Dict, ast.List, ast.Tuple, ast.Set)):
                return True

    saw_raise = any(isinstance(stmt, ast.Raise) for stmt in body)
    if not saw_raise:
        return True

    return False


def find_violations(tree: ast.AST) -> List[str]:
    violations: List[str] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler):
            if handler_is_generic(node) and body_masks_error(node.body):
                if node.type is None:
                    violations.append("bare `except:` found; catch a specific exception instead")
                elif is_name(node.type, "BaseException"):
                    violations.append("`except BaseException` found; do not catch system-exit/interruption paths")
                else:
                    violations.append("generic `except Exception` masks failures; translate explicitly and re-raise with cause")
    return violations


def block(reason: str, additional_context: str) -> None:
    print(json.dumps({
        "decision": "block",
        "reason": reason,
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": additional_context
        }
    }))


def main() -> int:
    payload = load_payload()
    file_path = payload.get("tool_input", {}).get("file_path", "")

    if not file_path or not is_production_python(file_path):
        return 0

    if not os.path.exists(file_path):
        return 0

    try:
        source = open(file_path, "r", encoding="utf-8").read()
        tree = ast.parse(source, filename=file_path)
    except SyntaxError as exc:
        block(
            reason=f"Syntax error in {file_path}: {exc.msg} at line {exc.lineno}.",
            additional_context="Fix syntax errors before continuing."
        )
        return 0

    violations = find_violations(tree)
    if violations:
        joined = "; ".join(violations[:4])
        block(
            reason=f"Unsafe error handling detected in {file_path}: {joined}.",
            additional_context=(
                "Do not swallow exceptions. Catch specific exception types, preserve the original cause with "
                "`raise NewError(...) from exc`, and add or update unhappy-path tests."
            )
        )
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())