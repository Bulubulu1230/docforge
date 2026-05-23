"""Code Parser — AST parsing utilities for multiple languages."""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass
from typing import Any


@dataclass
class ParsedNode:
    """Generic AST node representation across languages."""
    kind: str  # function | class | method | variable | import
    name: str
    line: int = 0
    end_line: int = 0
    parent: str = ""
    attributes: dict[str, Any] | None = None


class CodeParser:
    """Language-agnostic code parsing utilities."""

    @staticmethod
    def parse_python(source: str) -> list[ParsedNode]:
        """Parse Python source and return structured nodes."""
        try:
            tree = ast.parse(source)
        except SyntaxError:
            return []

        nodes: list[ParsedNode] = []

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                nodes.append(ParsedNode(
                    kind="function",
                    name=node.name,
                    line=node.lineno,
                    end_line=getattr(node, "end_lineno", node.lineno),
                    attributes={
                        "async": isinstance(node, ast.AsyncFunctionDef),
                        "args": [a.arg for a in node.args.args],
                        "docstring": ast.get_docstring(node),
                        "decorators": [_expr_to_str(d) for d in node.decorator_list],
                    },
                ))
            elif isinstance(node, ast.ClassDef):
                nodes.append(ParsedNode(
                    kind="class",
                    name=node.name,
                    line=node.lineno,
                    end_line=getattr(node, "end_lineno", node.lineno),
                    attributes={
                        "bases": [_expr_to_str(b) for b in node.bases],
                        "docstring": ast.get_docstring(node),
                    },
                ))
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    nodes.append(ParsedNode(kind="import", name=alias.name, line=node.lineno))
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [a.name for a in node.names]
                nodes.append(ParsedNode(
                    kind="import", name=node.module, line=node.lineno,
                    attributes={"names": names, "level": node.level},
                ))

        return nodes

    @staticmethod
    def parse_javascript(source: str) -> list[ParsedNode]:
        """Regex-based JavaScript/TypeScript parsing."""
        nodes: list[ParsedNode] = []

        # Functions
        for m in re.finditer(r"(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*\(([^)]*)\)", source):
            nodes.append(ParsedNode(
                kind="function", name=m.group(1),
                line=source[:m.start()].count("\n") + 1,
                attributes={"params": [p.strip() for p in m.group(2).split(",") if p.strip()]},
            ))

        # Classes
        for m in re.finditer(r"(?:export\s+)?class\s+(\w+)(?:\s+extends\s+(\w+))?", source):
            nodes.append(ParsedNode(
                kind="class", name=m.group(1),
                line=source[:m.start()].count("\n") + 1,
                attributes={"extends": m.group(2)},
            ))

        # Arrow functions
        for m in re.finditer(r"(?:export\s+)?(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?\(", source):
            nodes.append(ParsedNode(
                kind="function", name=m.group(1),
                line=source[:m.start()].count("\n") + 1,
                attributes={"arrow": True},
            ))

        # Imports
        for m in re.finditer(r"""import\s+.*?from\s+['"](.+?)['"]""", source):
            nodes.append(ParsedNode(kind="import", name=m.group(1), line=source[:m.start()].count("\n") + 1))

        return nodes

    @staticmethod
    def extract_docstrings_python(source: str) -> dict[int, str]:
        """Extract all docstrings with their line numbers."""
        try:
            tree = ast.parse(source)
        except SyntaxError:
            return {}

        result: dict[int, str] = {}
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)):
                ds = ast.get_docstring(node)
                if ds:
                    result[node.lineno] = ds
        return result

    @staticmethod
    def find_complex_functions(source: str, *, threshold: int = 10) -> list[dict[str, Any]]:
        """Find Python functions with high cyclomatic complexity."""
        try:
            tree = ast.parse(source)
        except SyntaxError:
            return []

        complex_funcs: list[dict[str, Any]] = []

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                complexity = 1
                for child in ast.walk(node):
                    if isinstance(child, (ast.If, ast.While, ast.For, ast.ExceptHandler,
                                          ast.With, ast.Assert, ast.BoolOp)):
                        complexity += 1
                    if isinstance(child, ast.BoolOp):
                        complexity += len(child.values) - 1

                if complexity >= threshold:
                    complex_funcs.append({
                        "name": node.name,
                        "line": node.lineno,
                        "complexity": complexity,
                    })

        return complex_funcs

    @staticmethod
    def detect_patterns(source: str, language: str = "python") -> dict[str, list[str]]:
        """Detect common design patterns in source code."""
        patterns: dict[str, list[str]] = {}

        if language == "python":
            # Singleton pattern
            if "__new__" in source and "cls._instance" in source:
                patterns.setdefault("singleton", []).append("Singleton detected")

            # Factory pattern
            if re.search(r"def\s+create_\w+", source):
                factories = re.findall(r"def\s+(create_\w+)", source)
                patterns.setdefault("factory", []).extend(factories)

            # Observer pattern
            if re.search(r"(?:subscribe|on_\w+|emit|notify)", source):
                patterns.setdefault("observer", []).append("Event/observer pattern")

            # Decorator pattern
            if re.search(r"@wraps|functools\.wraps", source):
                patterns.setdefault("decorator", []).append("Decorator pattern")

        return patterns


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _expr_to_str(node: ast.expr) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return f"{_expr_to_str(node.value)}.{node.attr}"
    if isinstance(node, ast.Call):
        return _expr_to_str(node.func)
    if isinstance(node, ast.Constant):
        return repr(node.value)
    return "..."
