# AIM System Design Architecture

## Overview

This document describes the high-level system architecture for AIM (AI Intelligent Memory), a persistent, secure, and interoperable memory infrastructure for AI agents.

## Architectural Principles

1. **Local-first**: All data resides locally by default; no mandatory cloud dependencies
2. **Model-independent**: No dependency on specific LLM providers or agent frameworks
3. **Multi-agent**: Designed for concurrent agent operation with isolation
4. **Security-by-design**: Capability-based access control enforced at every layer
5. **Transactional consistency**: ACID guarantees for memory operations
6. **Auditability**: Complete operation history with tamper-evident logs
7. **Extensibility**: Modular monolith allowing future decomposition
8. **Developer experience**: Multiple interfaces (REST, SDK, MCP, CLI, Dashboard)

## Logical Architecture Layers

```
┌─────────────────────────────────────────────────────────────────┐
│ LAYER 1 — CONSUMERS                                              │
│  AI Agents • Human Developers • External Apps • Agent Frameworks │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│ LAYER 2 — INTEGRATION INTERFACES                                 │
│  REST API • MCP Server • Python SDK • CLI • Web Dashboard       │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│ LAYER 3 — AIMer CONTROL PLANE                                    │
│  Identity Registry • Access Control • Partition Manager         │
│  Transaction Manager • Version Manager • Audit Manager          │
│  Context Manager • Event Manager                                │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│ LAYER 4 — MEMORY INTELLIGENCE ENGINE                             │
│  Ingestion • Extraction • Classification • Retrieval/Ranking    │
│  Deduplication • Conflict Detection • Consolidation             │
│  Context Unification • Semantic Indexing                        │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│ LAYER 5 — PERSISTENCE AND INDEXING                               │
│  Project Databases • Agent Partitions • Shared Knowledge        │
│  Memory Records • Memory Versions • Audit Events                │
│  Context Snapshots • Full-text Indexes • Vector Indexes (opt)   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│ LAYER 6 — INFRASTRUCTURE                                         │
│  Filesystem • Configuration • Encryption • Backups              │
│  Recovery • Logging • Monitoring                                 │
└─────────────────────────────────────────────────────────────────┘
```

## Component Responsibilities

### AIM Core (Layers 4-5)

The memory infrastructure layer responsible for:
- Project creation and registration
- Agent registration
- Memory storage and retrieval
- Private and shared memory partitions
- Memory classification (working, episodic, semantic, procedural)
- Version history management
- Persistence via SQLite
- Search and indexing (FTS5 + optional embeddings)
- Data export and recovery

### AIMer Control Plane (Layer 3)

The trusted management and governance layer:
- Agent authentication and identity verification
- Project membership verification
- Permission enforcement (capability-based)
- Partition management
- Transaction management (ACID)
- Version management (immutable versions)
- Audit management (tamper-evident logs)
- Memory publication and sharing workflows
- Context construction pipeline
- Conflict detection
- Memory lifecycle management

**Key Principle**: AIMer is primarily deterministic software. AI may assist with categorization, relevance ranking, semantic deduplication, summarization, and conflict detection. Security enforcement, permission checks, transaction integrity, and access decisions are ALWAYS performed by deterministic application logic.

### Integration Interfaces (Layer 2)

All interfaces communicate with the same AIM application services:
- **REST API**: Versioned OpenAPI endpoints
- **Python SDK**: Idiomatic client library
- **MCP Server**: Official MCP protocol implementation
- **CLI**: Typer + Rich for developer workflows
- **Web Dashboard**: React + TypeScript + Vite

## Data Organization

```
~/.aim/
├── config/
│   └── settings.toml
├── registry/
│   └── registry.db          # Installation-level registry
├── projects/
│   └── {project-name}/
│       ├── memory.db        # Per-project SQLite database
│       ├── backups/
│       └── exports/
├── logs/
└── keys/
```

- One installation-level registry database
- One SQLite database per project (WAL mode)
- Logical partitions within project databases
- Shared knowledge stored separately from private agent partitions
- No independent physical database per agent (initial version)
- All operations through AIMer authenticated interfaces

## Trust Boundaries

```
┌────────────────────────────────────────────────────────────────┐
│                    TRUSTED: AIMer Process                       │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐ │
│  │  Identity   │  │   Access    │  │     Transaction         │ │
│  │  Registry   │  │   Control   │  │     Manager             │ │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘ │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐ │
│  │  Partition  │  │   Version   │  │      Audit              │ │
│  │  Manager    │  │   Manager   │  │      Manager            │ │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘ │
└────────────────────────────────────────────────────────────────┘
                              │
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
    ┌───────────────┐ ┌───────────────┐ ┌───────────────┐
    │  REST API     │ │  MCP Server   │ │    CLI        │
    │  (FastAPI)    │ │  (MCP SDK)    │ │  (Typer)      │
    └───────────────┘ └───────────────┘ └───────────────┘
              │               │               │
              └───────────────┼───────────────┘
                              ▼
┌────────────────────────────────────────────────────────────────┐
│                 UNTRUSTED: External Consumers                  │
│  AI Agents • Applications • Human Users • Agent Frameworks     │
└────────────────────────────────────────────────────────────────┘
```

### Security Enforcement Points

1. **Authentication**: Every request validated at API gateway layer
2. **Authorization**: Capability checks at AIMer control plane (Layer 3)
3. **Partition Isolation**: Enforced at storage layer (Layer 5)
4. **Audit Logging**: All operations recorded before commit
5. **Credential Management**: Scoped credentials, no plaintext secrets

## Concurrency Model

- **SQLite WAL Mode**: Readers don't block writers, writers don't block readers
- **Optimistic Concurrency Control**: Expected version checking on updates
- **Transaction Serialization**: SQLite SERIALIZABLE isolation for critical sections
- **Limitations**: SQLite supports one writer at a time; not suited for high-write throughput

## Deployment Model

### Initial: Modular Monolith
- Single process hosting all layers
- SQLite for persistence
- Local filesystem for configuration and keys
- No external dependencies (Redis, Kafka, etc.)

### Future: Decomposed Services
- Registry service (multi-project)
- Project database service (per-project isolation)
- AIMer control plane service
- Intelligence engine service (optional, LLM-dependent)
- API gateway

## Technology Stack

| Layer | Technology | Rationale |
|-------|------------|-----------|
| Backend | Python 3.12+, FastAPI | Modern async, type-safe, OpenAPI native |
| ORM | SQLAlchemy 2.0 + Alembic | Mature, async support, migrations |
| Database | SQLite (WAL) | Zero-config, ACID, FTS5, portable |
| Search | SQLite FTS5 → optional embeddings | Built-in, no external deps initially |
| API | FastAPI + Pydantic v2 | Auto OpenAPI, validation |
| MCP | Official Python MCP SDK | Protocol compliance |
| CLI | Typer + Rich | Developer-friendly |
| Frontend | React 18 + TypeScript + Vite | Modern, maintainable |
| Testing | Pytest + pytest-asyncio | Comprehensive async testing |
| Config | TOML | Human-readable, typed |

## Module Boundaries

```
core/aim/
├── identity/        # Agent identity, credentials, authentication
├── projects/        # Project lifecycle, registry
├── agents/          # Agent registration, profiles
├── partitions/      # Partition management, isolation
├── memories/        # Memory CRUD, classification
├── permissions/     # Capability-based access control
├── transactions/    # ACID transaction management
├── versioning/      # Immutable version history
├── audit/           # Tamper-evident audit logging
├── retrieval/       # Search, ranking, filtering
├── context/         # Context construction pipeline
├── intelligence/    # AI-assisted operations (optional)
└── storage/         # Database abstraction, migrations
```

Each module exposes a clear service interface. Modules communicate via dependency injection, not direct imports of implementation details.

## Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| SQLite write contention | High write throughput blocked | WAL mode, batch operations, future sharding |
| No physical isolation between agents | Malicious local process reads other partitions | OS-level isolation for untrusted processes; document threat model |
| LLM-dependent features | Vendor lock-in, availability | Optional intelligence module, provider-independent interfaces |
| Schema evolution | Breaking changes | Alembic migrations, versioned API, backward compatibility |
| Audit log tampering | Compliance failure | Hash-chained audit log (future), append-only storage |

## Open Decisions

1. **Credential format**: JWT vs opaque tokens vs mTLS (ADR-001)
2. **Audit log integrity**: Hash chaining vs Merkle tree vs external log (ADR-002)
3. **Embedding provider interface**: Abstract base class design (ADR-003)
4. **Multi-tenancy model**: Single process vs process-per-project (ADR-004)
5. **Backup format**: SQL dump vs custom format vs point-in-time recovery (ADR-005)