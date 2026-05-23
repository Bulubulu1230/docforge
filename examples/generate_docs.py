"""Example: Generate complete documentation for a repository."""

import sys
import os

# Add parent directory to path for local development
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.engines.doc_engine import DocEngine, DocConfig


def main():
    """Generate all documentation for a repository."""
    # Configure
    config = DocConfig(
        repo_path=".",
        output_dir="./docs",
        project_name="My Project",
        project_description="An example project to demonstrate DocForge documentation generation.",
        generate_readme=True,
        generate_api_docs=True,
        generate_architecture=True,
        generate_changelog=True,
        output_format="markdown",
        # ai_enabled=True,
        # ai_api_key="sk-...",
        # ai_model="gpt-4",
    )

    # Initialize engine
    engine = DocEngine(config)

    # Run pipeline
    print("=" * 60)
    print("  DocForge — AI Documentation Generator")
    print("=" * 60)
    print()

    output = engine.run()

    # Write output
    written = engine.write(output)

    print()
    print("=" * 60)
    print(f"  ✅ Generated {len(written)} documentation files:")
    for path in written:
        print(f"     📄 {path}")
    print("=" * 60)


if __name__ == "__main__":
    main()
