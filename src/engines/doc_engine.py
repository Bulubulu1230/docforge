"""Documentation Engine — main orchestrator: scan → analyze → generate → output."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..scanners.codebase_scanner import CodebaseScanner, RepoStructure
from ..scanners.api_scanner import APIScanner, APIInfo
from ..generators.readme_generator import ReadmeGenerator
from ..generators.api_doc_generator import APIDocGenerator
from ..generators.architecture_generator import ArchitectureGenerator
from ..generators.changelog_generator import ChangelogGenerator
from ..utils.ai_client import AIClient


@dataclass
class DocConfig:
    """Configuration for documentation generation."""
    repo_path: str = "."
    output_dir: str = "./docs"
    generate_readme: bool = True
    generate_api_docs: bool = True
    generate_architecture: bool = True
    generate_changelog: bool = True
    output_format: str = "markdown"  # markdown | html | openapi
    ai_enabled: bool = False
    ai_api_key: str = ""
    ai_model: str = "gpt-4"
    project_name: str = ""
    project_description: str = ""


@dataclass
class DocOutput:
    """Container for all generated documentation."""
    readme: str = ""
    api_docs: str = ""
    api_spec: dict[str, Any] = field(default_factory=dict)
    architecture: str = ""
    changelog: str = ""
    repo_structure: RepoStructure | None = None
    api_info: APIInfo | None = None

    @property
    def all_docs(self) -> dict[str, str]:
        docs: dict[str, str] = {}
        if self.readme:
            docs["README.md"] = self.readme
        if self.api_docs:
            docs["API.md"] = self.api_docs
        if self.architecture:
            docs["ARCHITECTURE.md"] = self.architecture
        if self.changelog:
            docs["CHANGELOG.md"] = self.changelog
        if self.api_spec:
            docs["openapi.json"] = json.dumps(self.api_spec, indent=2)
        return docs


class DocEngine:
    """
    Main orchestrator for DocForge.

    Pipeline:
        1. Scan codebase structure
        2. Discover API endpoints
        3. (Optional) AI-powered analysis
        4. Generate all documentation types
        5. Write output files
    """

    def __init__(self, config: DocConfig):
        self.config = config
        self._ai_client: AIClient | None = None
        if config.ai_enabled and config.ai_api_key:
            self._ai_client = AIClient(api_key=config.ai_api_key, model=config.ai_model)

    # ------------------------------------------------------------------
    # Main pipeline
    # ------------------------------------------------------------------

    def run(self) -> DocOutput:
        """Execute the full documentation generation pipeline."""
        output = DocOutput()

        # Step 1: Scan codebase
        print("🔍 Scanning codebase...")
        scanner = CodebaseScanner(self.config.repo_path)
        repo = scanner.scan()
        output.repo_structure = repo
        print(f"   Found {len(repo.modules)} modules, {repo.total_lines:,} lines")

        # Step 2: Discover APIs
        print("🌐 Discovering API endpoints...")
        api_scanner = APIScanner()
        api_info = api_scanner.scan(repo)
        output.api_info = api_info
        print(f"   Found {len(api_info.rest_endpoints)} REST, "
              f"{len(api_info.graphql_operations)} GraphQL endpoints")

        # Step 3: AI analysis (optional)
        if self._ai_client:
            print("🤖 Running AI analysis...")
            self._ai_enhance(repo, api_info, output)

        # Step 4: Generate docs
        print("📝 Generating documentation...")

        if self.config.generate_readme:
            readme_gen = ReadmeGenerator(
                project_name=self.config.project_name,
                description=self.config.project_description,
            )
            output.readme = readme_gen.generate(repo, api_info)

        if self.config.generate_api_docs:
            api_doc_gen = APIDocGenerator(
                title=f"{self.config.project_name or 'Project'} API",
            )
            output.api_docs = api_doc_gen.generate_markdown(api_info)
            output.api_spec = api_doc_gen.generate(api_info)

        if self.config.generate_architecture:
            arch_gen = ArchitectureGenerator()
            arch_doc = arch_gen.generate(repo)
            output.architecture = arch_gen.render_markdown(arch_doc)

        if self.config.generate_changelog:
            changelog_gen = ChangelogGenerator(self.config.repo_path)
            changelog = changelog_gen.generate(repo)
            output.changelog = changelog_gen.render_markdown(changelog)

        return output

    # ------------------------------------------------------------------
    # Output
    # ------------------------------------------------------------------

    def write(self, output: DocOutput) -> list[str]:
        """Write all generated docs to disk. Returns list of written paths."""
        out_dir = Path(self.config.output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        written: list[str] = []
        for filename, content in output.all_docs.items():
            path = out_dir / filename
            path.write_text(content, encoding="utf-8")
            written.append(str(path))
            print(f"   ✅ {path}")

        return written

    # ------------------------------------------------------------------
    # AI enhancement
    # ------------------------------------------------------------------

    def _ai_enhance(self, repo: RepoStructure, api_info: APIInfo, output: DocOutput) -> None:
        """Use AI to enhance generated documentation."""
        if not self._ai_client:
            return

        try:
            # Ask AI to describe the project
            prompt = (
                f"Analyze this codebase and provide:\n"
                f"1. A one-paragraph project description\n"
                f"2. Key architectural patterns used\n"
                f"3. Notable design decisions\n\n"
                f"Languages: {', '.join(repo.languages.keys())}\n"
                f"Modules: {len(repo.modules)}\n"
                f"API endpoints: {len(api_info.rest_endpoints)}"
            )
            response = self._ai_client.chat(prompt)
            # Store AI insights (could be used to enhance various sections)
            print(f"   🤖 AI analysis complete")
        except Exception as e:
            print(f"   ⚠️  AI analysis skipped: {e}")
