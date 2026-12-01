q# AIM — AI Intelligent Memory

**Persistent, secure, and interoperable memory infrastructure for AI agents.**

## Overview

AIM (AI Intelligent Memory) provides a local-first, model-independent memory and governance layer that enables multiple AI agents to maintain, retrieve, manage, and share persistent knowledge across projects, interactions, and sessions — while preserving ownership, access control, and consistency.

### Key Properties

- **Local-first**: All data resides on your machine; no mandatory cloud dependencies
- **Model-independent**: Works with OpenAI, Anthropic, Google, local models, custom agents
- **Multi-agent**: Designed for concurrent agent operation with strong isolation
- **Security-by-design**: Capability-based access control enforced at every layer
- **Transactional**: ACID guarantees for all memory operations
- **Auditable**: Complete, tamper-evident operation history
- **Extensible**: Modular architecture with clean interfaces

## Architecture

```
┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐
│   Agents    │  │   Humans    │  │  Apps       │  │  Frameworks │  │  ...        │
└──────┬──────┘  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘
       │                │                │                │                │
       └────────────────┼────────────────┼────────────────┼────────────────┘
                        ▼
         ┌─────────────────────────────────────┐
         │      Integration Interfaces          │
         │  REST API • MCP • Python SDK • CLI  │
         └────────────────┬────────────────────┘
                          ▼
         ┌─────────────────────────────────────┐
         │           AIMer Control Plane        │
         │  Auth • Permissions • Transactions  │
         │  Versioning • Audit • Context       │
         └────────────────┬────────────────────┘
                          ▼
         ┌─────────────────────────────────────┐
         │       Memory Intelligence Engine     │
         │  Retrieval • Ranking • Conflict Det. │
         │  Classification • Deduplication     │
         └────────────────┬────────────────────┘
                          ▼
         ┌─────────────────────────────────────┐
         │         Persistence (SQLite)         │
         │  Per-project DB • FTS5 • WAL Mode   │
         └─────────────────────────────────────┘
```

## Memory Model

| Type | Purpose | Examples |
|------|---------|----------|
| **Working** | Current task context, transient observations | "User asked for auth module" |
| **Episodic** | Past interactions, events, decisions | "Code review on PR #123" |
| **Semantic** | Established facts, project knowledge | "Project uses FastAPI + SQLite" |
| **Procedural** | Workflows, instructions, methods | "Deployment checklist" |

**Visibility scopes**: `agent_private` (default), `project_shared` (explicit publish), `user_global` (future)

## Quick Start

```bash
# Install (when packaged)
pip install aim-memory

# Initialize
aim init

# Create project
aim project create --name "my-project" --description "My AI project"

# Register agent
aim agent register --project "my-project" --name "coder" --role "coder"

# Store memory
aim memory add --project "my-project" --type semantic \
  --title "Architecture Decision" \
  --content "We use REST over GraphQL for simplicity" \
  --tags architecture,api

# Search
aim memory search --project "my-project" --query "architecture"

# Construct context for agent
aim context get --project "my-project" --request "Implement user authentication"
```

## Interfaces

| Interface | Status | Use Case |
|-----------|--------|----------|
| **REST API** | Planned | Custom integrations, web dashboards |
| **MCP Server** | Planned | Claude, Cursor, VS Code integration |
| **Python SDK** | Planned | Programmatic access from Python agents |
| **CLI** | Planned | Developer workflows, debugging |
| **Web Dashboard** | Future | Visual memory exploration |

## Development Status

🚧 **Milestone 0: Architecture & Foundation** — *In Progress*

- [x] System architecture design
- [x] Data model & database schema
- [x] Security model & threat analysis
- [x] API contract design
- [x] Architecture Decision Records (10)
- [ ] Repository structure & configuration
- [ ] Initial implementation plan

See [Roadmap](docs/ROADMAP.md) for detailed milestones.

## Documentation

| Document | Description |
|----------|-------------|
| [System Design](docs/architecture/system-design.md) | High-level architecture |
| [Data Model](docs/architecture/data-model.md) | Entity relationships, SQL schema |
| [Security Model](docs/architecture/security-model.md) | Threat model, auth, authorization |
| [API Design](docs/architecture/api-design.md) | REST endpoints, MCP tools, SDK |
| [ADRs](docs/decisions/) | Architecture Decision Records |

## Technology Stack

- **Language**: Python 3.12+
- **Framework**: FastAPI, Pydantic v2
- **Database**: SQLite (WAL mode) + FTS5
- **ORM**: SQLAlchemy 2.0 + Alembic
- **MCP**: Official Python MCP SDK
- **CLI**: Typer + Rich
- **Frontend**: React 18 + TypeScript + Vite (future)
- **Testing**: Pytest + pytest-asyncio

## Contributing

AIM is in early development. Architecture reviews welcome before implementation begins.

## License

MIT License — see [LICENSE](LICENSE) for details.

---

*AIM: Giving AI agents a memory they can trust.*
