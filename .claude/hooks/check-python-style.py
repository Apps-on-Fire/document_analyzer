#!/usr/bin/env python3
from __future__ import annotations

import argparse
import ast
import json
import sys
from pathlib import Path


BANNED_MODULE_NAMES = {
    "helpers.py",
    "helper.py",
    "utils.py",
    "util.py",
    "misc.py",
    "common.py",
}

BANNED_CLASS_SUFFIXES = ("Manager", "Helper", "Utils", "Processor", "Handler")
BANNED_FUNCTION_NAMES = {
    "handle",
    "process",
    "run",
    "do_it",
    "stuff",
    "data",
    "helper",
    "util",
}
BANNED_VARIABLE_NAMES = {
    "data",
    "info",
    "obj",
    "thing",
    "stuff",
    "val",
    "temp",
    "tmp",
    "misc",
}
BOOLEAN_PREFIXES = ("is_", "has_", "can_", "should_", "was_", "were_")

MAX_FUNCTION_LINES = 60
MAX_CLASS_LINES = 350


def read_hook_input() -> dict:
    raw = sys.stdin.read().strip()
    if not raw:
        return {}
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {}


def extract_file_path(payload: dict) -> Path | None:
    file_path = payload.get("tool_input", {}).get("file_path")
    if not file_path:
        return None
    path = Path(file_path)
    if not path.exists() or path.suffix != ".py":
        return None
    return path


def is_test_or_script(path: Path) -> bool:
    path_str = str(path).replace("\\", "/")
    return (
        "/tests/" in path_str
        or path.name.startswith("test_")
        or path.name == "conftest.py"
        or "/scripts/" in path_str
        or path.name in {"manage.py"}
    )


def get_end_lineno(node: ast.AST) -> int:
    end_lineno = getattr(node, "end_lineno", None)
    if isinstance(end_lineno, int):
        return end_lineno
    return getattr(node, "lineno", 1)


def node_line_span(node: ast.AST) -> int:
    return get_end_lineno(node) - getattr(node, "lineno", 1) + 1


def add_error(errors: list[str], path: Path, message: str) -> None:
    errors.append(f"{path}: {message}")


def infer_boolean_from_annotation(node: ast.AST) -> bool:
    annotation = getattr(node, "annotation", None)
    if annotation is None:
        return False
    if isinstance(annotation, ast.Name) and annotation.id == "bool":
        return True
    return False


class StyleVisitor(ast.NodeVisitor):
    def __init__(self, path: Path) -> None:
        self.path = path
        self.errors: list[str] = []

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        for alias in node.names:
            if alias.name == "*":
                add_error(
                    self.errors,
                    self.path,
                    f"line {node.lineno}: wildcard imports are not allowed",
                )
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        if node.name.endswith(BANNED_CLASS_SUFFIXES):
            add_error(
                self.errors,
                self.path,
                f"line {node.lineno}: class name '{node.name}' is too vague; use a responsibility-revealing noun",
            )

        span = node_line_span(node)
        if span > MAX_CLASS_LINES:
            add_error(
                self.errors,
                self.path,
                f"line {node.lineno}: class '{node.name}' is {span} lines; split large classes by responsibility",
            )

        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._check_function(node)
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._check_function(node)
        self.generic_visit(node)

    def _check_function(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        if node.name in BANNED_FUNCTION_NAMES:
            add_error(
                self.errors,
                self.path,
                f"line {node.lineno}: function name '{node.name}' is too vague; use a verb phrase that reveals intent",
            )

        if len(node.name) < 3 and not node.name.startswith("_"):
            add_error(
                self.errors,
                self.path,
                f"line {node.lineno}: function name '{node.name}' is too short; use a more descriptive name",
            )

        span = node_line_span(node)
        if span > MAX_FUNCTION_LINES:
            add_error(
                self.errors,
                self.path,
                f"line {node.lineno}: function '{node.name}' is {span} lines; split it into smaller focused functions",
            )

        for arg in [*node.args.args, *node.args.kwonlyargs]:
            if arg.arg in BANNED_VARIABLE_NAMES:
                add_error(
                    self.errors,
                    self.path,
                    f"line {node.lineno}: parameter name '{arg.arg}' is too vague",
                )

            if infer_boolean_from_annotation(arg) and not arg.arg.startswith(BOOLEAN_PREFIXES):
                add_error(
                    self.errors,
                    self.path,
                    f"line {node.lineno}: boolean parameter '{arg.arg}' should start with is_/has_/can_/should_/was_/were_",
                )

    def visit_Assign(self, node: ast.Assign) -> None:
        for target in node.targets:
            if isinstance(target, ast.Name):
                self._check_variable_name(target.id, node.lineno)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        if isinstance(node.target, ast.Name):
            self._check_variable_name(node.target.id, node.lineno)
            if infer_boolean_from_annotation(node) and not node.target.id.startswith(BOOLEAN_PREFIXES):
                add_error(
                    self.errors,
                    self.path,
                    f"line {node.lineno}: boolean variable '{node.target.id}' should start with is_/has_/can_/should_/was_/were_",
                )
        self.generic_visit(node)

    def _check_variable_name(self, name: str, lineno: int) -> None:
        if name in BANNED_VARIABLE_NAMES:
            add_error(
                self.errors,
                self.path,
                f"line {lineno}: variable name '{name}' is too vague",
            )

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        if node.type is None:
            add_error(
                self.errors,
                self.path,
                f"line {node.lineno}: bare except is not allowed",
            )

        if isinstance(node.type, ast.Name) and node.type.id == "Exception":
            if len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
                add_error(
                    self.errors,
                    self.path,
                    f"line {node.lineno}: 'except Exception: pass' is not allowed",
                )

        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        if (
            isinstance(node.func, ast.Name)
            and node.func.id == "print"
            and not is_test_or_script(self.path)
        ):
            add_error(
                self.errors,
                self.path,
                f"line {node.lineno}: avoid print() in application code; use structured logging or return values",
            )
        self.generic_visit(node)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices={"pre", "post"}, required=True)
    args = parser.parse_args()

    payload = read_hook_input()
    path = extract_file_path(payload)
    if path is None:
        return 0

    if path.name in BANNED_MODULE_NAMES:
        print(
            f"{path}: module name '{path.name}' is too generic; use a name that reveals the file responsibility",
            file=sys.stderr,
        )
        return 2

    try:
        source = path.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"{path}: could not read file: {exc}", file=sys.stderr)
        return 1

    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        print(f"{path}: syntax error: {exc}", file=sys.stderr)
        return 2

    visitor = StyleVisitor(path)
    visitor.visit(tree)

    if visitor.errors:
        for error in visitor.errors:
            print(error, file=sys.stderr)
        return 2

    return 0


if __name__ == "__main__":
    raise SystemExit(main())