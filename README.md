# 🔥 DocForge

### AI-powered documentation generation from codebases — zero manual effort

---

> **60% of developers** say their documentation is outdated.
> **Teams spend 20%** of their time writing and maintaining docs.
> **Most repositories** have incomplete or missing documentation entirely.

**DocForge** solves this. Point it at any codebase and it will:

1. **Scan** the repository structure, parse ASTs across 6 languages
2. **Discover** REST and GraphQL API endpoints automatically
3. **Analyze** code patterns, dependencies, and architecture
4. **Generate** comprehensive, accurate documentation — powered by AI

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         DocForge Pipeline                           │
│                                                                     │
│  ┌──────────┐    ┌──────────────────────────────────┐    ┌────────┐│
│  │          │    │        Codebase Scanner           │    │        ││
│  │          │───▶│  • Python / JS / TS / Go / Rust   │    │        ││
│  │  Your    │    │  • AST parsing & signature extract│    │ README ││
│  │  Code    │    └──────────────────────────────────┘    │  .md   ││
│  │  Repo    │                                            │        ││
│  │          │    ┌──────────────────────────────────┐    │ API    ││
│  │          │───▶│         API Scanner              │───▶│  .md   ││
│  │          │    │  • REST (Flask/FastAPI/Express)   │    │        ││
│  │          │    │  • GraphQL type & operation detect │    │ OpenAPI││
│  └──────────┘    └──────────────┬───────────────────┘    │  .json ││
│                                 │                         │        ││
│                                 ▼                         │ ARCH   ││
│                  ┌──────────────────────────────┐         │  .md   ││
│                  │     AI Analysis Engine        │         │        ││
│                  │                              │         │ Change ││
│                  │  1. Structure Analysis        │         │  log   ││
│                  │  2. API Discovery             │────────▶│  .md   ││
│                  │  3. Pattern Recognition       │         │        ││
│                  │  4. Architecture Mapping      │         └────────┘│
│                  │  5. Doc Generation            │                   │
│                  └──────────────────────────────┘                   │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 📊 Token Usage

DocForge is designed for large codebases. Here's what to expect:

| Operation | Tokens | Notes |
|-----------|--------|-------|
| Codebase scan | 200K – 500K | Depends on repo size |
| API doc generation | ~300K | REST + GraphQL analysis |
| Full repo documentation | 2M – 5M | All doc types combined |
| Daily heavy usage | 15M+ | Continuous documentation |

---

## 🌐 Supported Languages

| Language | Parser | Features |
|----------|--------|----------|
| **Python** | AST (stdlib) | Functions, classes, imports, decorators, docstrings, complexity analysis |
| **JavaScript** | Regex | Functions, arrow functions, classes, imports, Express routes |
| **TypeScript** | Regex | All JS features + interfaces, types, NestJS decorators |
| **Go** | Regex | Functions, structs, methods, packages, Gin/Echo routes |
| **Rust** | Regex | Functions, structs, traits, impls, modules |
| **Solidity** | Regex | Contracts, functions, events, modifiers |

---

## 📄 Output Formats

- **Markdown** — GitHub/GitLab compatible documentation files
- **OpenAPI 3.0** — Machine-readable API specs (`openapi.json`)
- **HTML** — Standalone documentation pages (planned)

---

## 🚀 Quick Start

### Installation

```bash
git clone https://github.com/Bulubulu1230/docforge.git
cd docforge
pip install -r requirements.txt
```

### Generate docs for any repository

```python
from src.engines.doc_engine import DocEngine, DocConfig

config = DocConfig(
    repo_path="/path/to/your/project",
    output_dir="./docs",
    project_name="My Project",
    generate_readme=True,
    generate_api_docs=True,
    generate_architecture=True,
    generate_changelog=True,
)

engine = DocEngine(config)
output = engine.run()
written = engine.write(output)

print(f"Generated {len(written)} documentation files!")
```

### Or run the example

```bash
python examples/generate_docs.py
```

### API docs only

```bash
python examples/api_docs.py /path/to/project
```

### With AI enhancement

```python
config = DocConfig(
    repo_path="./my-project",
    ai_enabled=True,
    ai_api_key="sk-...",
    ai_model="gpt-4",
)
```

---

## 📁 Project Structure

```
docforge/
├── src/
│   ├── scanners/
│   │   ├── codebase_scanner.py   # Repo structure & AST parsing
│   │   └── api_scanner.py        # REST & GraphQL endpoint detection
│   ├── generators/
│   │   ├── readme_generator.py    # README generation
│   │   ├── api_doc_generator.py   # OpenAPI/Swagger spec generation
│   │   ├── architecture_generator.py  # Dependency graphs & diagrams
│   │   └── changelog_generator.py # Git history changelogs
│   ├── engines/
│   │   └── doc_engine.py          # Main orchestrator pipeline
│   └── utils/
│       ├── ai_client.py           # LLM API client with CoT
│       └── code_parser.py         # Multi-language AST utilities
├── config/
│   └── default.yaml               # Default configuration
├── examples/
│   ├── generate_docs.py           # Full doc generation example
│   └── api_docs.py                # API doc generation example
├── tests/
├── setup.py
├── requirements.txt
├── LICENSE                        # MIT
└── README.md
```

---

## 🔍 What DocForge Discovers

- **Module structure** — every file, its language, line count, imports
- **Function signatures** — names, parameters, return types, decorators
- **Class hierarchies** — bases, methods, attributes
- **REST endpoints** — from Flask, FastAPI, Express, NestJS, Gin, Echo
- **GraphQL schemas** — types, queries, mutations, subscriptions
- **Dependency graphs** — internal module dependencies
- **Design patterns** — singleton, factory, observer, decorator
- **Code complexity** — cyclomatic complexity analysis
- **Git history** — categorized changelogs with statistics

---

## 📜 License

MIT License — Copyright (c) 2025 Bulubulu1230

---

<p align="center">
  <b>Built with 🔥 by DocForge — Stop writing docs. Start generating them.</b>
</p>
