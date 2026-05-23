"""Codebase Scanner — scan repository structure, parse AST, extract code elements."""

from __future__ import annotations

import ast
import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

@dataclass
class FunctionSignature:
    name: str
    params: list[str]
    return_type: str | None = None
    docstring: str | None = None
    line: int = 0
    decorators: list[str] = field(default_factory=list)


@dataclass
class ClassInfo:
    name: str
    bases: list[str]
    methods: list[FunctionSignature] = field(default_factory=list)
    attributes: list[str] = field(default_factory=list)
    docstring: str | None = None
    line: int = 0


@dataclass
class ModuleInfo:
    path: str
    language: str
    functions: list[FunctionSignature] = field(default_factory=list)
    classes: list[ClassInfo] = field(default_factory=list)
    imports: list[str] = field(default_factory=list)
    exports: list[str] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)
    lines: int = 0


@dataclass
class RepoStructure:
    root: str
    modules: list[ModuleInfo] = field(default_factory=list)
    file_tree: dict[str, Any] = field(default_factory=dict)
    languages: dict[str, int] = field(default_factory=dict)
    total_lines: int = 0

    @property
    def summary(self) -> str:
        lang = ", ".join(f"{k}: {v}" for k, v in sorted(self.languages.items(), key=lambda x: -x[1]))
        return (
            f"Repository: {self.root}\n"
            f"Modules: {len(self.modules)}\n"
            f"Languages: {lang}\n"
            f"Total lines: {self.total_lines:,}"
        )


# ---------------------------------------------------------------------------
# Language-specific parsers
# ---------------------------------------------------------------------------

class _PythonParser:
    """Extract functions, classes, imports from Python source via ``ast``."""

    @staticmethod
    def parse(source: str, path: str) -> ModuleInfo:
        tree = ast.parse(source, filename=path)
        functions: list[FunctionSignature] = []
        classes: list[ClassInfo] = []
        imports: list[str] = []

        for node in ast.iter_child_nodes(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions.append(_PythonParser._func(node))
            elif isinstance(node, ast.ClassDef):
                classes.append(_PythonParser._class(node))
            elif isinstance(node, ast.Import):
                imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.append(node.module)

        return ModuleInfo(
            path=path,
            language="python",
            functions=functions,
            classes=classes,
            imports=imports,
            lines=len(source.splitlines()),
        )

    @staticmethod
    def _func(node: ast.FunctionDef | ast.AsyncFunctionDef) -> FunctionSignature:
        params = [arg.arg for arg in node.args.args]
        ret = ast.dump(node.returns) if node.returns else None
        ds = ast.get_docstring(node)
        decos = [_dec_name(d) for d in node.decorator_list]
        return FunctionSignature(
            name=node.name, params=params, return_type=ret,
            docstring=ds, line=node.lineno, decorators=decos,
        )

    @staticmethod
    def _class(node: ast.ClassDef) -> ClassInfo:
        bases = [_dec_name(b) for b in node.bases]
        methods = []
        attrs: list[str] = []
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                methods.append(_PythonParser._func(child))
            elif isinstance(child, ast.AnnAssign) and isinstance(child.target, ast.Name):
                attrs.append(child.target.id)
        return ClassInfo(
            name=node.name, bases=bases, methods=methods,
            attributes=attrs, docstring=ast.get_docstring(node), line=node.lineno,
        )


def _dec_name(node: ast.expr) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return f"{_dec_name(node.value)}.{node.attr}"
    if isinstance(node, ast.Call):
        return _dec_name(node.func)
    return "?"


class _JSParser:
    """Regex-based extraction for JavaScript / TypeScript files."""

    _FUNC_RE = re.compile(
        r"(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*\(([^)]*)\)", re.MULTILINE
    )
    _ARROW_RE = re.compile(
        r"(?:export\s+)?(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?\(([^)]*)\)\s*=>", re.MULTILINE
    )
    _CLASS_RE = re.compile(r"(?:export\s+)?class\s+(\w+)(?:\s+extends\s+(\w+))?", re.MULTILINE)
    _IMPORT_RE = re.compile(r"""(?:import\s+.*?from\s+['"](.+?)['"]|require\s*\(\s*['"](.+?)['"]\s*\))""", re.MULTILINE)
    _ROUTE_RE = re.compile(r"""(?:app|router)\.(get|post|put|delete|patch)\s*\(\s*['"]([^'"]+)['"]""", re.MULTILINE)

    @staticmethod
    def parse(source: str, path: str, lang: str = "javascript") -> ModuleInfo:
        functions = []
        for m in _JSParser._FUNC_RE.finditer(source):
            functions.append(FunctionSignature(name=m.group(1), params=_split_params(m.group(2)), line=source[:m.start()].count("\n") + 1))
        for m in _JSParser._ARROW_RE.finditer(source):
            functions.append(FunctionSignature(name=m.group(1), params=_split_params(m.group(2)), line=source[:m.start()].count("\n") + 1))

        classes = []
        for m in _JSParser._CLASS_RE.finditer(source):
            classes.append(ClassInfo(name=m.group(1), bases=[m.group(2)] if m.group(2) else [], line=source[:m.start()].count("\n") + 1))

        imports = [m.group(1) or m.group(2) for m in _JSParser._IMPORT_RE.finditer(source)]

        return ModuleInfo(path=path, language=lang, functions=functions, classes=classes, imports=imports, lines=len(source.splitlines()))


class _GoParser:
    """Regex-based Go parser."""

    _FUNC_RE = re.compile(r"func\s+(?:\(\s*\w+\s+\*?(\w+)\s*\)\s+)?(\w+)\s*\(([^)]*)\)\s*(?:\(([^)]*)\)|(\w+))?", re.MULTILINE)
    _IMPORT_RE = re.compile(r'"([^"]+)"', re.MULTILINE)

    @staticmethod
    def parse(source: str, path: str) -> ModuleInfo:
        functions = []
        classes: list[ClassInfo] = {}
        for m in _GoParser._FUNC_RE.finditer(source):
            receiver, name, params, ret1, ret2 = m.groups()
            sig = FunctionSignature(name=name, params=_split_params(params), return_type=ret1 or ret2, line=source[:m.start()].count("\n") + 1)
            if receiver:
                if receiver not in classes:
                    classes[receiver] = ClassInfo(name=receiver, bases=[])
                classes[receiver].methods.append(sig)
            else:
                functions.append(sig)

        imports_block = re.search(r"import\s*\((.*?)\)", source, re.DOTALL)
        imports = _GoParser._IMPORT_RE.findall(imports_block.group(1)) if imports_block else []

        return ModuleInfo(path=path, language="go", functions=functions, classes=list(classes.values()), imports=imports, lines=len(source.splitlines()))


class _RustParser:
    """Regex-based Rust parser."""

    _FUNC_RE = re.compile(r"(?:pub\s+)?(?:async\s+)?fn\s+(\w+)(?:<[^>]*>)?\s*\(([^)]*)\)\s*(?:->\s*(\S+))?", re.MULTILINE)
    _STRUCT_RE = re.compile(r"(?:pub\s+)?struct\s+(\w+)", re.MULTILINE)
    _USE_RE = re.compile(r"use\s+([\w:]+)", re.MULTILINE)

    @staticmethod
    def parse(source: str, path: str) -> ModuleInfo:
        functions = [FunctionSignature(name=m.group(1), params=_split_params(m.group(2)), return_type=m.group(3), line=source[:m.start()].count("\n") + 1) for m in _RustParser._FUNC_RE.finditer(source)]
        classes = [ClassInfo(name=m.group(1), bases=[]) for m in _RustParser._STRUCT_RE.finditer(source)]
        imports = [m.group(1) for m in _RustParser._USE_RE.finditer(source)]
        return ModuleInfo(path=path, language="rust", functions=functions, classes=classes, imports=imports, lines=len(source.splitlines()))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

LANG_EXTENSIONS: dict[str, str] = {
    ".py": "python", ".js": "javascript", ".jsx": "javascript",
    ".ts": "typescript", ".tsx": "typescript", ".go": "go",
    ".rs": "rust", ".sol": "solidity",
}

SKIP_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv", "dist",
    "build", ".tox", ".mypy_cache", ".pytest_cache", "target",
}


def _split_params(raw: str | None) -> list[str]:
    if not raw:
        return []
    return [p.strip().split(":")[0].strip().split("=")[0].strip() for p in raw.split(",") if p.strip()]


# ---------------------------------------------------------------------------
# Main scanner
# ---------------------------------------------------------------------------

class CodebaseScanner:
    """Walk a repository and produce structured :class:`RepoStructure`."""

    def __init__(self, root: str, *, max_file_size: int = 500_000):
        self.root = Path(root).resolve()
        self.max_file_size = max_file_size

    def scan(self) -> RepoStructure:
        repo = RepoStructure(root=str(self.root))
        file_tree: dict[str, Any] = {}

        for dirpath, dirnames, filenames in os.walk(self.root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            rel_dir = os.path.relpath(dirpath, self.root)
            current = file_tree
            if rel_dir != ".":
                for part in rel_dir.split(os.sep):
                    current = current.setdefault(part, {})

            for fname in sorted(filenames):
                fpath = Path(dirpath) / fname
                ext = fpath.suffix.lower()
                lang = LANG_EXTENSIONS.get(ext)
                if lang is None:
                    continue
                if fpath.stat().st_size > self.max_file_size:
                    continue

                current[fname] = None  # leaf
                repo.languages[lang] = repo.languages.get(lang, 0) + 1

                try:
                    source = fpath.read_text(encoding="utf-8", errors="replace")
                except Exception:
                    continue

                module = self._parse_file(source, str(fpath), lang)
                if module:
                    repo.modules.append(module)
                    repo.total_lines += module.lines

        repo.file_tree = file_tree
        return repo

    # ------------------------------------------------------------------

    def _parse_file(self, source: str, path: str, lang: str) -> ModuleInfo | None:
        try:
            if lang == "python":
                return _PythonParser.parse(source, path)
            if lang in ("javascript", "typescript"):
                return _JSParser.parse(source, path, lang)
            if lang == "go":
                return _GoParser.parse(source, path)
            if lang == "rust":
                return _RustParser.parse(source, path)
        except Exception:
            pass
        return None
