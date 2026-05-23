"""Architecture Documentation Generator — dependency graphs & component diagrams."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

from ..scanners.codebase_scanner import ModuleInfo, RepoStructure


@dataclass
class Component:
    name: str
    kind: str  # module | class | service | library
    path: str = ""
    dependencies: list[str] = field(default_factory=list)
    description: str = ""


@dataclass
class ArchitectureDoc:
    components: list[Component] = field(default_factory=list)
    dependency_graph: dict[str, list[str]] = field(default_factory=dict)
    layers: dict[str, list[str]] = field(default_factory=dict)


class ArchitectureGenerator:
    """Generate architecture documentation with dependency graphs and ASCII diagrams."""

    def generate(self, repo: RepoStructure) -> ArchitectureDoc:
        doc = ArchitectureDoc()

        # Build components from modules
        for mod in repo.modules:
            component = Component(
                name=self._module_name(mod.path, repo.root),
                kind="module",
                path=mod.path,
                dependencies=self._resolve_deps(mod, repo),
            )
            doc.components.append(component)
            doc.dependency_graph[component.name] = component.dependencies

        # Detect layers
        doc.layers = self._detect_layers(doc.components)

        return doc

    def render_markdown(self, arch: ArchitectureDoc) -> str:
        lines = ["# Architecture Documentation\n"]

        # Component overview
        lines.append("## Components\n")
        lines.append("| Component | Type | Dependencies | Path |")
        lines.append("|-----------|------|-------------|------|")
        for c in arch.components:
            deps = ", ".join(c.dependencies[:5]) or "—"
            if len(c.dependencies) > 5:
                deps += f" (+{len(c.dependencies) - 5} more)"
            lines.append(f"| `{c.name}` | {c.kind} | {deps} | `{c.path}` |")
        lines.append("")

        # Dependency graph (ASCII)
        lines.append("## Dependency Graph\n")
        lines.append("```")
        lines.append(self._render_ascii_graph(arch.dependency_graph))
        lines.append("```\n")

        # Layer diagram
        if arch.layers:
            lines.append("## Layer Architecture\n")
            lines.append("```")
            lines.append(self._render_layer_diagram(arch.layers))
            lines.append("```\n")

        # Internal dependency details
        lines.append("## Dependency Details\n")
        for comp in arch.components:
            if comp.dependencies:
                lines.append(f"### `{comp.name}`\n")
                for dep in comp.dependencies:
                    lines.append(f"- → `{dep}`")
                lines.append("")

        return "\n".join(lines)

    # ------------------------------------------------------------------
    # ASCII rendering
    # ------------------------------------------------------------------

    @staticmethod
    def _render_ascii_graph(graph: dict[str, list[str]]) -> str:
        if not graph:
            return "(no dependencies detected)"

        lines: list[str] = []
        nodes = sorted(graph.keys())
        for node in nodes:
            deps = graph[node]
            if not deps:
                lines.append(f"  [{node}]")
            else:
                for dep in deps:
                    lines.append(f"  [{node}] ──────▶ [{dep}]")
        return "\n".join(lines)

    @staticmethod
    def _render_layer_diagram(layers: dict[str, list[str]]) -> str:
        lines: list[str] = []
        max_width = 60
        for layer_name, items in layers.items():
            header = f"┌─ {layer_name} " + "─" * (max_width - len(layer_name) - 4) + "┐"
            lines.append(header)
            for item in items:
                content = f"│  • {item}"
                padding = max_width - len(content) - 1
                lines.append(content + " " * max(0, padding) + "│")
            lines.append("└" + "─" * (max_width - 1) + "┘")
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _module_name(path: str, root: str) -> str:
        rel = path.replace(root, "").lstrip("/")
        return rel.rsplit(".", 1)[0].replace("/", ".")

    @staticmethod
    def _resolve_deps(mod: ModuleInfo, repo: RepoStructure) -> list[str]:
        internal_modules = {ArchitectureGenerator._module_name(m.path, repo.root) for m in repo.modules}
        deps: list[str] = []
        for imp in mod.imports:
            if imp in internal_modules or any(imp.startswith(m.split(".")[0]) for m in internal_modules):
                deps.append(imp)
        return sorted(set(deps))

    @staticmethod
    def _detect_layers(components: list[Component]) -> dict[str, list[str]]:
        layers: dict[str, list[str]] = defaultdict(list)
        for comp in components:
            name_lower = comp.name.lower()
            if any(k in name_lower for k in ("scanner", "parser", "reader")):
                layers["Input / Scanning"].append(comp.name)
            elif any(k in name_lower for k in ("generator", "writer", "renderer")):
                layers["Output / Generation"].append(comp.name)
            elif any(k in name_lower for k in ("engine", "orchestrator", "manager")):
                layers["Core / Engine"].append(comp.name)
            elif any(k in name_lower for k in ("util", "helper", "common", "client")):
                layers["Utilities"].append(comp.name)
            else:
                layers["Application"].append(comp.name)
        return dict(layers)
