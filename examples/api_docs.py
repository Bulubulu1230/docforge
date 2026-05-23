"""Example: Generate API documentation for a REST/GraphQL project."""

import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.scanners.codebase_scanner import CodebaseScanner
from src.scanners.api_scanner import APIScanner
from src.generators.api_doc_generator import APIDocGenerator


def main():
    """Generate API documentation only."""
    repo_path = sys.argv[1] if len(sys.argv) > 1 else "."

    print(f"Scanning {repo_path} for API endpoints...")

    # Scan codebase
    scanner = CodebaseScanner(repo_path)
    repo = scanner.scan()

    # Discover APIs
    api_scanner = APIScanner()
    api_info = api_scanner.scan(repo)

    print(f"\nFound {len(api_info.rest_endpoints)} REST endpoints")
    print(f"Found {len(api_info.graphql_types)} GraphQL types")
    print(f"Found {len(api_info.graphql_operations)} GraphQL operations\n")

    # Generate OpenAPI spec
    generator = APIDocGenerator(
        title="My API",
        version="1.0.0",
        description="Auto-generated API documentation",
        base_url="http://localhost:8000",
    )

    # Markdown output
    markdown = generator.generate_markdown(api_info)
    print("=== API Documentation (Markdown) ===\n")
    print(markdown[:2000])
    if len(markdown) > 2000:
        print(f"\n... ({len(markdown)} chars total)")

    # OpenAPI JSON output
    spec = generator.generate(api_info)
    print(f"\n=== OpenAPI Spec ===")
    print(f"Paths: {len(spec.get('paths', {}))}")
    print(f"Schemas: {len(spec.get('components', {}).get('schemas', {}))}")

    # Save
    output_dir = "./docs/api"
    os.makedirs(output_dir, exist_ok=True)

    with open(f"{output_dir}/api.md", "w") as f:
        f.write(markdown)
    with open(f"{output_dir}/openapi.json", "w") as f:
        json.dump(spec, f, indent=2)

    print(f"\n✅ Saved to {output_dir}/")


if __name__ == "__main__":
    main()
