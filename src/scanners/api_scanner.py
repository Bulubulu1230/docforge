"""API Scanner — detect REST and GraphQL endpoints from source code."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .codebase_scanner import ModuleInfo, RepoStructure


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

@dataclass
class EndpointParam:
    name: str
    location: str  # path | query | body | header
    type: str = "string"
    required: bool = True
    description: str = ""


@dataclass
class Endpoint:
    method: str
    path: str
    handler: str = ""
    params: list[EndpointParam] = field(default_factory=list)
    response_type: str = ""
    description: str = ""
    tags: list[str] = field(default_factory=list)
    source_file: str = ""
    line: int = 0


@dataclass
class GraphQLType:
    name: str
    fields: dict[str, str] = field(default_factory=dict)
    kind: str = "type"  # type | input | enum | interface


@dataclass
class GraphQLOperation:
    kind: str  # query | mutation | subscription
    name: str
    args: dict[str, str] = field(default_factory=dict)
    return_type: str = ""
    description: str = ""


@dataclass
class APIInfo:
    rest_endpoints: list[Endpoint] = field(default_factory=list)
    graphql_types: list[GraphQLType] = field(default_factory=list)
    graphql_operations: list[GraphQLOperation] = field(default_factory=list)
    base_paths: list[str] = field(default_factory=list)

    @property
    def has_rest(self) -> bool:
        return bool(self.rest_endpoints)

    @property
    def has_graphql(self) -> bool:
        return bool(self.graphql_types or self.graphql_operations)


# ---------------------------------------------------------------------------
# Patterns
# ---------------------------------------------------------------------------

# Python: Flask / FastAPI / Django patterns
_PY_ROUTE_PATTERNS = [
    # Flask: @app.route("/path", methods=["GET"])
    re.compile(
        r'@\w+\.(?:route|get|post|put|delete|patch)\s*\(\s*[\'"]([^\'"]+)[\'"]'
        r'(?:.*?methods\s*=\s*\[([^\]]+)\])?',
        re.DOTALL,
    ),
    # FastAPI: @app.get("/path")
    re.compile(
        r'@\w+\.(get|post|put|delete|patch|options|head)\s*\(\s*[\'"]([^\'"]+)[\'"]',
    ),
]

# JavaScript / TypeScript: Express / NestJS
_JS_ROUTE_PATTERNS = [
    # Express: router.get("/path", handler)
    re.compile(
        r'(?:app|router|server)\s*\.\s*(get|post|put|delete|patch|options|head)\s*\(\s*[\'"`]([^\'"`]+)[\'"`]',
    ),
    # NestJS: @Get("/path")
    re.compile(
        r'@(Get|Post|Put|Delete|Patch|Options|Head)\s*\(\s*[\'"`]?([^\'"`\)])[\'"`]?\s*\)',
    ),
]

# Go: Gin / Echo / net-http
_GO_ROUTE_PATTERNS = [
    re.compile(r'(\w+)\.(GET|POST|PUT|DELETE|PATCH|OPTIONS|HEAD)\s*\(\s*"([^"]+)"', re.IGNORECASE),
    re.compile(r'(?:HandleFunc|Handle)\s*\(\s*"([^"]+)"', re.IGNORECASE),
]

# GraphQL
_GQL_TYPE_RE = re.compile(r"(?:type|interface|input|enum)\s+(\w+)\s*(?:implements\s+\w+\s*)?\{([^}]*)\}", re.DOTALL)
_GQL_QUERY_RE = re.compile(r"(?:extend\s+)?type\s+(Query|Mutation|Subscription)\s*\{([^}]*)\}", re.DOTALL)
_GQL_FIELD_RE = re.compile(r"(\w+)(?:\(([^)]*)\))?\s*:\s*(\w+[\[\]!]*)")

# FastAPI parameter extraction
_FASTAPI_PARAM_RE = re.compile(r"def\s+\w+\s*\(([^)]*)\)", re.DOTALL)
_FASTAPI_PARAM_INDIV = re.compile(
    r"(\w+)\s*:\s*(\w+)(?:\s*=\s*[^,]+)?(?:\s*,)?",
)


# ---------------------------------------------------------------------------
# Scanner
# ---------------------------------------------------------------------------

class APIScanner:
    """Detect REST and GraphQL endpoints from scanned codebase."""

    def scan(self, repo: RepoStructure) -> APIInfo:
        api = APIInfo()

        for module in repo.modules:
            try:
                source = Path(module.path).read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue

            if module.language in ("python",):
                self._scan_python_routes(source, module, api)
            elif module.language in ("javascript", "typescript"):
                self._scan_js_routes(source, module, api)
            elif module.language == "go":
                self._scan_go_routes(source, module, api)

            self._scan_graphql(source, module, api)

        return api

    # ------------------------------------------------------------------

    def _scan_python_routes(self, source: str, module: ModuleInfo, api: APIInfo) -> None:
        # Flask-style
        for m in _PY_ROUTE_PATTERNS[0].finditer(source):
            path = m.group(1)
            methods_str = m.group(2) or "'GET'"
            methods = re.findall(r"'(\w+)'", methods_str.upper())
            for method in methods:
                api.rest_endpoints.append(Endpoint(
                    method=method, path=path, source_file=module.path,
                    line=source[:m.start()].count("\n") + 1,
                ))

        # FastAPI-style
        for m in _PY_ROUTE_PATTERNS[1].finditer(source):
            method = m.group(1).upper()
            path = m.group(2)
            api.rest_endpoints.append(Endpoint(
                method=method, path=path, source_file=module.path,
                line=source[:m.start()].count("\n") + 1,
            ))

    def _scan_js_routes(self, source: str, module: ModuleInfo, api: APIInfo) -> None:
        for m in _JS_ROUTE_PATTERNS[0].finditer(source):
            api.rest_endpoints.append(Endpoint(
                method=m.group(1).upper(), path=m.group(2),
                source_file=module.path, line=source[:m.start()].count("\n") + 1,
            ))
        for m in _JS_ROUTE_PATTERNS[1].finditer(source):
            api.rest_endpoints.append(Endpoint(
                method=m.group(1).upper(), path=m.group(2),
                source_file=module.path, line=source[:m.start()].count("\n") + 1,
            ))

    def _scan_go_routes(self, source: str, module: ModuleInfo, api: APIInfo) -> None:
        for m in _GO_ROUTE_PATTERNS[0].finditer(source):
            api.rest_endpoints.append(Endpoint(
                method=m.group(2).upper(), path=m.group(3),
                source_file=module.path, line=source[:m.start()].count("\n") + 1,
            ))
        for m in _GO_ROUTE_PATTERNS[1].finditer(source):
            api.rest_endpoints.append(Endpoint(
                method="GET", path=m.group(1),
                source_file=module.path, line=source[:m.start()].count("\n") + 1,
            ))

    def _scan_graphql(self, source: str, module: ModuleInfo, api: APIInfo) -> None:
        for m in _GQL_TYPE_RE.finditer(source):
            kind = "type"
            if source[m.start():].startswith("input"):
                kind = "input"
            elif source[m.start():].startswith("enum"):
                kind = "enum"
            elif source[m.start():].startswith("interface"):
                kind = "interface"
            fields = {}
            for fm in _GQL_FIELD_RE.finditer(m.group(2)):
                fields[fm.group(1)] = fm.group(3)
            api.graphql_types.append(GraphQLType(name=m.group(1), fields=fields, kind=kind))

        for m in _GQL_QUERY_RE.finditer(source):
            kind = m.group(1).lower()
            for fm in _GQL_FIELD_RE.finditer(m.group(2)):
                args = {}
                if fm.group(2):
                    for arg_m in re.finditer(r"(\w+)\s*:\s*(\w+[\[\]!]*)", fm.group(2)):
                        args[arg_m.group(1)] = arg_m.group(2)
                api.graphql_operations.append(GraphQLOperation(
                    kind=kind, name=fm.group(1), args=args, return_type=fm.group(3),
                ))
