"""README Generator — generate comprehensive README from codebase analysis."""

from __future__ import annotations

from typing import Any

from ..scanners.codebase_scanner import RepoStructure
from ..scanners.api_scanner import APIInfo


class ReadmeGenerator:
    """Produce a Markdown README from :class:`RepoStructure` and :class:`APIInfo`."""

    def __init__(
        self,
        *,
        project_name: str = "",
        description: str = "",
        badges: bool = True,
        include_api: bool = True,
        include_architecture: bool = True,
    ):
        self.project_name = project_name
        self.description = description
        self.badges = badges
        self.include_api = include_api
        self.include_architecture = include_architecture

    # ------------------------------------------------------------------
    # Public
    # ------------------------------------------------------------------

    def generate(self, repo: RepoStructure, api_info: APIInfo | None = None) -> str:
        name = self.project_name or repo.root.rsplit("/", 1)[-1]
        sections: list[str] = []

        # Header
        sections.append(self._header(name))

        # Badges
        if self.badges:
            sections.append(self._badges(repo, name))

        # Description
        sections.append(self._description(repo))

        # Features
        sections.append(self._features(repo, api_info))

        # Tech stack
        sections.append(self._tech_stack(repo))

        # Project structure
        sections.append(self._project_structure(repo))

        # Getting started
        sections.append(self._getting_started(repo, name))

        # API reference
        if self.include_api and api_info:
            sections.append(self._api_section(api_info))

        # Architecture
        if self.include_architecture:
            sections.append(self._architecture_section(repo))

        # Contributing / License
        sections.append(self._footer(name))

        return "\n".join(sections)

    # ------------------------------------------------------------------
    # Section builders
    # ------------------------------------------------------------------

    def _header(self, name: str) -> str:
        return f"# {name}\n\n{self.description}\n" if self.description else f"# {name}\n"

    @staticmethod
    def _badges(repo: RepoStructure, name: str) -> str:
        langs = sorted(repo.languages, key=lambda k: -repo.languages[k])
        primary = langs[0] if langs else "unknown"
        lines = [
            f"![Language](https://img.shields.io/badge/language-{primary}-blue)",
            f"![Modules](https://img.shields.io/badge/modules-{len(repo.modules)}-green)",
            f"![Lines](https://img.shields.io/badge/lines-{repo.total_lines:,}-orange)",
        ]
        return " ".join(lines) + "\n"

    @staticmethod
    def _description(repo: RepoStructure) -> str:
        total_classes = sum(len(m.classes) for m in repo.modules)
        total_funcs = sum(len(m.functions) for m in repo.modules)
        lines = [
            "## Overview\n",
            f"This project contains **{len(repo.modules)} modules** across "
            f"**{len(repo.languages)} languages**, totalling **{repo.total_lines:,} lines of code** "
            f"with **{total_classes} classes** and **{total_funcs} functions**.\n",
        ]
        return "\n".join(lines)

    @staticmethod
    def _features(repo: RepoStructure, api_info: APIInfo | None) -> str:
        lines = ["## Features\n"]
        for lang, count in sorted(repo.languages.items(), key=lambda x: -x[1]):
            lines.append(f"- **{lang.title()}** — {count} source files")
        if api_info:
            if api_info.rest_endpoints:
                lines.append(f"- **{len(api_info.rest_endpoints)} REST endpoints**")
            if api_info.graphql_operations:
                lines.append(f"- **{len(api_info.graphql_operations)} GraphQL operations**")
        lines.append("")
        return "\n".join(lines)

    @staticmethod
    def _tech_stack(repo: RepoStructure) -> str:
        imports: set[str] = set()
        for mod in repo.modules:
            for imp in mod.imports:
                top = imp.split(".")[0]
                if top and not top.startswith("_"):
                    imports.add(top)
        if not imports:
            return ""
        lines = ["## Tech Stack\n"]
        for imp in sorted(imports)[:30]:
            lines.append(f"- `{imp}`")
        if len(imports) > 30:
            lines.append(f"- ... and {len(imports) - 30} more")
        lines.append("")
        return "\n".join(lines)

    @staticmethod
    def _project_structure(repo: RepoStructure) -> str:
        lines = ["## Project Structure\n", "```"]
        lines.append(_tree_from_dict(repo.file_tree, prefix="", root_name="."))
        lines.append("```\n")
        return "\n".join(lines)

    @staticmethod
    def _getting_started(repo: RepoStructure, name: str) -> str:
        has_python = "python" in repo.languages
        lines = ["## Getting Started\n"]
        if has_python:
            lines.extend([
                "### Installation\n",
                "```bash",
                f"git clone https://github.com/user/{name}.git",
                f"cd {name}",
                "pip install -r requirements.txt",
                "```\n",
                "### Usage\n",
                "```python",
                f"# Example usage",
                "```",
            ])
        else:
            lines.extend([
                "```bash",
                f"git clone https://github.com/user/{name}.git",
                f"cd {name}",
                "```",
            ])
        lines.append("")
        return "\n".join(lines)

    @staticmethod
    def _api_section(api_info: APIInfo) -> str:
        if not api_info.rest_endpoints and not api_info.graphql_operations:
            return ""
        lines = ["## API\n"]
        if api_info.rest_endpoints:
            lines.append("### REST Endpoints\n")
            lines.append("| Method | Path | Description |")
            lines.append("|--------|------|-------------|")
            for ep in api_info.rest_endpoints[:20]:
                lines.append(f"| `{ep.method}` | `{ep.path}` | {ep.description or '—'} |")
            if len(api_info.rest_endpoints) > 20:
                lines.append(f"| | | *...and {len(api_info.rest_endpoints) - 20} more* |")
            lines.append("")
        if api_info.graphql_operations:
            lines.append("### GraphQL\n")
            for op in api_info.graphql_operations[:20]:
                lines.append(f"- **{op.kind}** `{op.name}` → `{op.return_type}`")
            lines.append("")
        return "\n".join(lines)

    @staticmethod
    def _architecture_section(repo: RepoStructure) -> str:
        lines = [
            "## Architecture\n",
            "```",
            "┌─────────────┐     ┌──────────────┐     ┌───────────────┐",
            "│   Input      │────▶│   Processing  │────▶│   Output      │",
            "└─────────────┘     └──────────────┘     └───────────────┘",
            "```",
            "",
        ]
        return "\n".join(lines)

    @staticmethod
    def _footer(name: str) -> str:
        return (
            "## Contributing\n\n"
            "Contributions are welcome! Please open an issue or submit a pull request.\n\n"
            "## License\n\n"
            "This project is licensed under the MIT License.\n"
        )


# ---------------------------------------------------------------------------
# Tree rendering helper
# ---------------------------------------------------------------------------

def _tree_from_dict(d: dict, prefix: str, root_name: str) -> str:
    lines = [root_name]
    entries = sorted(d.items(), key=lambda x: (x[1] is not None, x[0]))
    for i, (name, child) in enumerate(entries):
        connector = "├── " if i < len(entries) - 1 else "└── "
        if child is not None and isinstance(child, dict):
            lines.append(f"{prefix}{connector}{name}/")
            extension = "│   " if i < len(entries) - 1 else "    "
            sub = _tree_from_dict(child, prefix + extension, "")
            lines.append(sub.lstrip("\n"))
        else:
            lines.append(f"{prefix}{connector}{name}")
    return "\n".join(lines)
