# AIM — AI Intelligent Memory

### An Adaptive, Persistent and Context-Aware Memory Infrastructure for AI Systems

<p align="center">
  <strong>Giving AI systems the ability to retain, organize, retrieve and evolve information across interactions.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Status-Pre--Alpha-orange" alt="Pre-alpha">
  <img src="https://img.shields.io/badge/Python-3.12%2B-blue" alt="Python 3.12+">
  <img src="https://img.shields.io/badge/Storage-SQLite-003B57" alt="SQLite">
  <img src="https://img.shields.io/badge/API-FastAPI-009688" alt="FastAPI">
  <img src="https://img.shields.io/badge/License-MIT-green" alt="MIT License">
</p>

---

## 1. Overview

Modern AI systems are increasingly capable of reasoning, generating content and interacting with users. However, their ability to retain useful information across independent interactions remains limited.

Most AI applications rely on temporary conversational context, external retrieval systems or application-specific memory implementations. These approaches often lack a unified mechanism for managing information over extended periods.

**AIM (AI Intelligent Memory)** is an attempt to address this limitation.

AIM is an independent, modular memory infrastructure designed to provide AI agents and applications with persistent, structured and context-aware memory.

Rather than treating memory as an extension of an LLM's context window, AIM approaches it as a separate infrastructure layer responsible for:

- Memory formation and structured storage.
- Organization across projects, agents and partitions.
- Contextual information retrieval.
- Memory modification and version management.
- Permission-based access and isolation.
- Memory lifecycle management.
- Context construction and relevance evaluation.
- Auditability and controlled information management.

The long-term objective is to build an adaptive memory system capable of maintaining useful information, refining accumulated knowledge and making relevant context available when required.

## 2. Core Idea

AIM is built around a simple principle:

> Intelligence should not have to rediscover everything it has already learned or been told.

A conventional AI interaction can be represented as:

```text
Input → Context Window → Model → Response
```

AIM introduces an independent persistent memory layer:

```text
                         ┌──────────────────┐
                         │    AI Agent      │
                         └────────┬─────────┘
                                  │
                           Memory Request
                                  │
                         ┌────────▼─────────┐
                         │       AIM        │
                         │                  │
                         │ Memory Retrieval │
                         │ Context Assembly │
                         │ Memory Management│
                         └────────┬─────────┘
                                  │
                         ┌────────▼─────────┐
                         │ Persistent Memory│
                         │                  │
                         │  Projects        │
                         │  Agents          │
                         │  Memories        │
                         │  Versions        │
                         └──────────────────┘
```

The AI model handles reasoning and generation. AIM handles the persistent information layer that can support those operations.

This separation allows the memory infrastructure to remain independent of individual models and applications.

---

## 3. Architecture

AIM follows a modular architecture organized around three primary conceptual layers:

1. **AIM Core** — Foundational storage, data management and memory infrastructure.
2. **AIMer** — Memory-management and orchestration layer.
3. **AIM Interfaces** — External access through APIs, SDKs, CLI and MCP.

### 3.1 High-Level Architecture

```mermaid
flowchart TB
    USER["Users / Applications"]
    AGENT["AI Agents / LLM Applications"]

    subgraph INTERFACES["AIM Interfaces"]
        CLI["Command Line Interface"]
        API["REST API"]
        SDK["Python SDK"]
        MCP["MCP Server"]
    end

    subgraph MANAGEMENT["AIMer - Memory Management"]
        ORG["Memory Organization"]
        RET["Memory Retrieval"]
        CTX["Context Construction"]
        LIFE["Lifecycle Management"]
    end

    subgraph CORE["AIM Core"]
        REG["Project & Agent Registry"]
        MEM["Memory Services"]
        PART["Partition Management"]
        VER["Version Management"]
        PERM["Permissions"]
        AUD["Audit Infrastructure"]
    end

    subgraph STORAGE["Persistent Storage"]
        RDB[("Registry Database")]
        PDB[("Project Databases")]
        FTS["SQLite FTS5 Index"]
    end

    USER --> CLI
    AGENT --> API
    AGENT --> SDK
    AGENT --> MCP

    CLI --> ORG
    API --> ORG
    SDK --> ORG
    MCP --> ORG

    ORG --> REG
    ORG --> MEM
    ORG --> PART
    RET --> MEM
    CTX --> RET
    LIFE --> VER

    REG --> RDB
    MEM --> PDB
    PART --> PDB
    VER --> PDB
    AUD --> PDB
    MEM --> FTS
    RET --> FTS
```

The diagram represents the logical architecture. Not every conceptual component is exposed as a fully integrated end-to-end workflow yet.

### 3.2 AIM Core

AIM Core provides the foundational infrastructure.

Its responsibilities include:

- Project registration and management.
- Agent registration and credential management.
- Memory creation and modification.
- Partition management.
- Persistent database operations.
- Memory versioning.
- Permission management.
- Audit infrastructure.
- Search and retrieval support.

### 3.3 AIMer

AIMer represents the higher-level memory-management and orchestration layer.

Its intended responsibilities include:

- Organizing accumulated information.
- Coordinating memory retrieval.
- Constructing relevant context.
- Managing memory lifecycle operations.
- Identifying conflicting or outdated information.
- Supporting future memory consolidation and adaptive prioritization.

### 3.4 AIM Interfaces

AIM exposes multiple integration mechanisms:

| Interface | Technology | Purpose |
|---|---|---|
| CLI | Typer, Rich | Terminal-based management |
| REST API | FastAPI | HTTP-based application integration |
| Python SDK | Python | Programmatic integration |
| MCP Server | Model Context Protocol | Compatible AI-agent integration |

---

## 4. Memory Architecture

AIM treats memory as structured information rather than an unorganized collection of conversational transcripts.

### 4.1 Memory Organization

The underlying architecture supports organization through:

- **Projects:** Independent application or workspace contexts.
- **Agents:** Individual entities interacting with AIM.
- **Partitions:** Logical memory boundaries.
- **Memories:** Individual persistent information records.
- **Versions:** Historical representations of modified memories.
- **Audit Events:** Records associated with important system operations.

### 4.2 Memory Types

The architecture defines four conceptual memory categories:

| Type | Purpose |
|---|---|
| Episodic | Information associated with experiences and events |
| Semantic | Facts, concepts and general knowledge |
| Procedural | Instructions, processes and learned procedures |
| Working | Information relevant to ongoing tasks |

These categories provide a foundation for differentiated retrieval and memory prioritization.

### 4.3 Memory Lifecycle

AIM's intended lifecycle extends beyond simply storing and retrieving information.

```mermaid
flowchart TD
    A["Information Input"]
    B["Memory Processing"]
    C["Validation"]
    D["Classification"]
    E["Persistent Storage"]
    F["Indexing"]
    G["Contextual Retrieval"]
    H["Relevance Evaluation"]
    I["Context Assembly"]
    J["AI Agent"]
    K["Memory Update"]
    L["Version Creation"]
    M["Audit Record"]
    N["Archival / Deletion"]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
    G --> H
    H --> I
    I --> J
    J --> K
    K --> L
    L --> M
    M --> E
    E --> N
```

The lifecycle is an architectural representation. Some stages are implemented independently, while complete automated memory formation and consolidation remain development objectives.

---

## 5. Retrieval and Context Construction

A persistent memory system is useful only when it can identify the information relevant to a particular interaction.

AIM incorporates a retrieval infrastructure based on SQLite FTS5 and relevance-oriented ranking.

### 5.1 Retrieval Pipeline

```mermaid
flowchart TD
    A["Incoming Query"]
    B["Query Processing"]
    C["SQLite FTS5 Search"]
    D["BM25 Ranking"]
    E["Memory-Type Weighting"]
    F["Recency Weighting"]
    G["Candidate Evaluation"]
    H["Context Selection"]
    I["Token Budget Management"]
    J["Context Snapshot"]
    K["Context Output"]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
    G --> H
    H --> I
    I --> J
    J --> K
```

### 5.2 Retrieval Capabilities

The implemented retrieval infrastructure includes:

- SQLite FTS5 full-text search.
- BM25-based relevance ranking.
- Memory-type weighting.
- Recency-based scoring.
- Hybrid retrieval ranking.
- Context token-budget management.
- Conflict detection.
- Staleness detection.
- Context snapshots.

### 5.3 Context Construction

Context construction is responsible for selecting and organizing information before it is supplied to an AI application.

The intended process is:

1. Retrieve potentially relevant memories.
2. Evaluate their relevance and metadata.
3. Identify conflicting or potentially outdated information.
4. Respect the available token budget.
5. Construct the resulting context.
6. Maintain context snapshots for traceability.

This creates an intermediate information layer between an AI agent and its persistent memory.

---

## 6. Storage Architecture

AIM uses a hybrid SQLite-based storage architecture with a database-per-project design.

Instead of placing all information inside a single undifferentiated database, registry information is separated from individual project memory stores.

### 6.1 Storage Layout

The default storage configuration is:

```text
~/.aim/
│
├── registry/
│   └── registry.db
│
├── projects/
│   └── <project_id>/
│       └── memory.db
│
├── config/
│   └── settings.toml
│
├── keys/
│   └── security-related keys
│
└── cli/
    └── config.json
```

### 6.2 Database Responsibilities

| Database | Responsibility |
|---|---|
| `registry.db` | Project and agent registry information |
| `memory.db` | Project-specific memory and associated records |

### 6.3 Storage Technologies

| Technology | Purpose |
|---|---|
| SQLite | Persistent relational storage |
| WAL Mode | Improved concurrent database access |
| SQLite FTS5 | Full-text indexing |
| BM25 | Search relevance ranking |
| SQLAlchemy | Database abstraction |
| aiosqlite | Asynchronous SQLite operations |
| Alembic | Database migration infrastructure |

The project database configuration includes connection-pool settings, foreign-key enforcement and SQLite concurrency controls.

---

## 7. Security and Data Integrity

Security and controlled information management are important architectural considerations.

AIM incorporates several mechanisms intended to protect the integrity and organization of stored information.

### 7.1 Agent Credentials

Agent credentials use Argon2id-based password hashing.

The architecture also defines credential rotation and agent-specific access.

### 7.2 Permission Model

The permission system defines the following capabilities:

| Permission | Description |
|---|---|
| READ | Read permitted memories |
| WRITE | Create or modify memories |
| ARCHIVE | Archive memories |
| PUBLISH | Publish memories to permitted partitions |
| DELETE | Delete permitted resources |
| ADMINISTER | Perform administrative operations |

### 7.3 Partition-Based Isolation

Memory partitions provide logical separation between different agents and project-level information.

The current architecture includes private and shared project partitions.

### 7.4 Audit Integrity

AIM implements a SHA-256 hash-chain-based audit mechanism.

Conceptually, each audit record is linked to the preceding record:

```mermaid
flowchart LR
    A["Event 1"] --> B["Event 2"]
    B --> C["Event 3"]
    C --> D["Event 4"]

    A -.-> H1["Hash 1"]
    B -.-> H2["Hash 2"]
    C -.-> H3["Hash 3"]
    D -.-> H4["Hash 4"]
```

The mechanism supports sequence tracking, chain verification and detection of historical record modifications.

**Important:** Hash-chain integrity does not independently guarantee security against an attacker who can modify the entire underlying database. Additional storage protection and operational controls are necessary.

### 7.5 Current Security Limitations

AIM is still under active development. Authentication middleware, consistent authorization enforcement, rate limiting and comprehensive security validation remain areas requiring further work.

It should not currently be treated as production-hardened infrastructure.

---

## 8. Technology Stack

AIM is primarily implemented in Python.

| Technology | Role |
|---|---|
| Python 3.12+ | Primary implementation language |
| FastAPI | REST API |
| Pydantic | Data validation |
| Pydantic Settings | Configuration management |
| SQLAlchemy | Database abstraction |
| SQLite | Persistent storage |
| aiosqlite | Asynchronous database operations |
| Alembic | Migration tooling |
| Argon2 | Credential hashing |
| Cryptography | Cryptographic infrastructure |
| Typer | CLI framework |
| Rich | Terminal presentation |
| HTTPX | HTTP client |
| Model Context Protocol | Agent integration |
| pytest | Automated testing |
| Ruff | Linting and formatting |
| MyPy | Static type checking |

### Optional Integrations

AIM also defines optional dependencies for:

| Extra | Purpose |
|---|---|
| `mcp` | Model Context Protocol integration |
| `embeddings` | Sentence Transformers and PyTorch |
| `openai` | OpenAI integration |
| `ollama` | Ollama integration |
| `dashboard` | Additional FastAPI and Jinja2 dependencies |

These integrations are optional and are not required for the basic core installation.

---

## 9. Installation and Setup

### 9.1 Prerequisites

Before installing AIM, ensure that you have:

- Python 3.12 or later.
- Git.
- pip.
- A terminal environment.

Verify your installation:

```bash
python3 --version
pip3 --version
git --version
```

### 9.2 Clone the Repository

```bash
git clone https://github.com/Smit-Kamatnurkar/AIM.git
```

Navigate into the repository:

```bash
cd AIM
```

### 9.3 Create a Virtual Environment

```bash
python3 -m venv .venv
```

Activate it on macOS or Linux:

```bash
source .venv/bin/activate
```

On Windows:

```powershell
.venv\Scripts\activate
```

### 9.4 Upgrade pip

```bash
python -m pip install --upgrade pip
```

### 9.5 Install AIM

Install the core package:

```bash
pip install -e .
```

For development and testing:

```bash
pip install -e ".[dev]"
```

For API server execution, install the additional server dependencies:

```bash
pip install -e ".[dashboard]"
```

For MCP integration:

```bash
pip install -e ".[mcp]"
```

To install all declared optional integrations:

```bash
pip install -e ".[all]"
```

---

## 10. Getting Started

### 10.1 Verify the Installation

After installation, verify that the CLI is available:

```bash
aim --help
```

The command should display the available command groups.

### 10.2 Start the REST API

Run:

```bash
aim-api
```

The default server configuration uses:

```text
Host: 127.0.0.1
Port: 8000
```

The API initializes the storage infrastructure when it starts.

### 10.3 Verify the Server

In another terminal:

```bash
curl http://127.0.0.1:8000/health
```

Expected response:

```json
{
  "status": "healthy",
  "version": "0.1.0-dev",
  "database": "connected"
}
```

### 10.4 Explore the API

Open the interactive Swagger documentation:

```text
http://127.0.0.1:8000/docs
```

Alternative documentation:

```text
http://127.0.0.1:8000/redoc
```

OpenAPI specification:

```text
http://127.0.0.1:8000/openapi.json
```

---

## 11. Working with AIM

### 11.1 CLI

AIM provides a command-line interface through Typer and Rich.

Display available commands:

```bash
aim --help
```

Inspect individual command groups:

```bash
aim project --help
aim agent --help
aim memory --help
aim partition --help
aim config --help
```

### 11.2 Project Management

Create a project:

```bash
aim project create "My AI Project"
```

List registered projects:

```bash
aim project list
```

Display project information:

```bash
aim project show <project_id>
```

Select an active project:

```bash
aim project select <project_id>
```

### 11.3 REST API

The REST API exposes HTTP endpoints for project, agent, partition and memory operations.

Some of the available project endpoints include:

| Method | Endpoint | Operation |
|---|---|---|
| GET | `/health` | Health information |
| GET | `/api/v1/projects` | List projects |
| POST | `/api/v1/projects` | Create project |
| GET | `/api/v1/projects/{id}` | Retrieve project |
| PATCH | `/api/v1/projects/{id}` | Update project |
| POST | `/api/v1/projects/{id}/archive` | Archive project |
| DELETE | `/api/v1/projects/{id}` | Delete project |

Memory endpoints include:

| Method | Endpoint | Operation |
|---|---|---|
| POST | `/api/v1/projects/{id}/memories` | Create memory |
| GET | `/api/v1/projects/{id}/memories` | List memories |
| GET | `/api/v1/projects/{id}/memories/{memory_id}` | Retrieve memory |
| PATCH | `/api/v1/projects/{id}/memories/{memory_id}` | Update memory |
| DELETE | `/api/v1/projects/{id}/memories/{memory_id}` | Archive or delete memory |
| POST | `/api/v1/projects/{id}/search` | Search memories |
| GET | `/api/v1/projects/{id}/memories/{memory_id}/history` | Retrieve memory history |
| POST | `/api/v1/projects/{id}/memories/{memory_id}/restore` | Restore a version |
| POST | `/api/v1/projects/{id}/memories/{memory_id}/publish` | Publish memory |

The API documentation at `/docs` provides the request schemas and endpoint specifications.

### 11.4 Python SDK

AIM includes a Python SDK intended to simplify application-level interaction with the memory infrastructure.

It provides a programmatic interface for working with AIM without requiring applications to directly manage the underlying database implementation.

### 11.5 MCP Integration

AIM includes a Model Context Protocol server implementation.

Its purpose is to expose memory operations to compatible MCP clients and AI applications.

The registered entrypoint is:

```bash
aim-mcp
```

The configured default transport is standard input/output (stdio).

MCP integration requires the optional MCP dependency:

```bash
pip install -e ".[mcp]"
```

Client-specific configuration and protocol validation are still areas of development.

---

## 12. Development and Testing

AIM uses pytest for automated testing and MyPy and Ruff for code-quality validation.

### 12.1 Install Development Dependencies

```bash
pip install -e ".[dev]"
```

### 12.2 Run the Test Suite

```bash
pytest
```

Run with verbose output:

```bash
pytest -v
```

Run a specific test:

```bash
pytest tests/path/to/test_file.py -v
```

### 12.3 Test Coverage

The project has a configured coverage workflow:

```bash
pytest --cov=core --cov=apps --cov-report=term-missing
```

### 12.4 Static Type Checking

```bash
mypy .
```

### 12.5 Linting

```bash
ruff check .
```

### 12.6 Formatting

```bash
ruff format .
```

---

## 13. Project Structure

The repository follows a modular organization.

```text
AIM/
│
├── apps/
│   ├── api/
│   │   ├── main.py
│   │   ├── agents.py
│   │   ├── memories.py
│   │   └── partitions.py
│   │
│   ├── cli/
│   │   └── main.py
│   │
│   └── mcp/
│       └── MCP server implementation
│
├── core/
│   └── aim/
│       ├── agents/
│       ├── audit/
│       ├── context/
│       ├── exceptions/
│       ├── identity/
│       ├── memories/
│       ├── partitions/
│       ├── permissions/
│       ├── projects/
│       ├── retrieval/
│       ├── storage/
│       ├── utils/
│       └── versioning/
│
├── sdk/
│   └── python/
│
├── config/
│
├── docs/
│
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── security/
│   ├── api/
│   ├── sdk/
│   ├── mcp/
│   ├── cli/
│   └── e2e/
│
├── .gitignore
├── DEVELOPMENT_STATUS.md
├── pyproject.toml
└── README.md
```

The structure separates shared memory infrastructure from application interfaces and external integration mechanisms.

---

## 14. Development Status

AIM is currently in **Pre-Alpha development**.

The foundational architecture and several core components have been implemented. However, additional integration, testing and security work is required before the system can be considered production-ready.

### 14.1 Implemented Components

| Component | Current Status |
|---|---|
| Project registry | Implemented |
| Agent management | Implemented |
| Partition management | Implemented |
| Memory CRUD | Implemented |
| SQLite storage | Implemented |
| WAL configuration | Implemented |
| FTS5 search | Implemented |
| BM25 retrieval | Implemented |
| Memory versioning | Implemented |
| Optimistic concurrency | Implemented |
| Permission infrastructure | Implemented |
| SHA-256 audit hash chain | Implemented |
| Context construction | Implemented |
| Conflict and staleness detection | Implemented |
| REST API | Basic implementation |
| CLI | Basic implementation |
| Python SDK | Initial implementation |
| MCP server | Initial implementation |

### 14.2 Reported Testing Results

The latest development-status report records:

| Metric | Result |
|---|---:|
| Automated tests passing | 71 |
| Reported coverage | 83% |
| MyPy | Reported passing |

These are reported development results, not independently reproduced release guarantees. API, SDK, MCP, CLI, security and end-to-end test suites still require broader validation.

### 14.3 Current Limitations

The following areas require further work:

- Authentication middleware and consistent authorization enforcement.
- Complete access-policy integration.
- Transaction management.
- Database migration support for project databases.
- Backup and recovery.
- Rate limiting.
- Comprehensive API validation.
- MCP protocol testing.
- SDK integration testing.
- CLI authentication and diagnostics.
- Expanded end-to-end testing.
- Remaining Ruff lint issues.

AIM should be considered an experimental infrastructure project at this stage.

---

## 15. Roadmap

AIM's development is envisioned across four broad stages.

### Version 1 — Foundational Memory Infrastructure

**Objective:** Establish a functional and persistent memory layer.

- Persistent storage.
- Project and agent management.
- Structured memory organization.
- Memory CRUD and versioning.
- Search and retrieval.
- Context construction.
- Permission infrastructure.
- CLI, API, SDK and MCP interfaces.
- Foundational automated tests.

### Version 2 — Advanced Memory Management

**Objective:** Improve the quality and consistency of stored information.

- Memory consolidation.
- Memory deduplication.
- Advanced conflict resolution.
- Improved retrieval mechanisms.
- Better temporal relevance.
- More sophisticated lifecycle management.
- Enhanced security and recovery.

### Version 3 — Adaptive and Intelligent Memory

**Objective:** Introduce more sophisticated memory-management mechanisms.

- Adaptive memory prioritization.
- Long-term information refinement.
- Temporal reasoning.
- Contextual associations.
- Continual memory optimization.
- Intelligent memory formation and updating.

### Version 4 — Interoperability and Ecosystem

**Objective:** Establish AIM as a reusable memory infrastructure for different AI applications.

- Expanded agent integrations.
- Additional SDKs.
- Distributed deployment.
- Alternative storage backends.
- Cross-agent memory coordination.
- Synchronization mechanisms.
- Scalable multi-agent memory infrastructure.

The roadmap describes intended development direction, not functionality currently available in the repository.

---

## 16. Design Philosophy

AIM is based on several fundamental principles:

**1. Memory should be persistent.**

Useful information should remain available beyond individual conversations and temporary context windows.

**2. Memory should be structured.**

Information should be organized into meaningful records and relationships rather than accumulated indiscriminately.

**3. Retrieval should be contextual.**

The system should prioritize relevance instead of relying exclusively on chronological storage or exact keyword matching.

**4. Memory should evolve.**

Information should be modifiable, versioned, refined and eventually eligible for archival or deletion.

**5. Memory should be controlled.**

Users and applications should retain control over how information is accessed and managed.

**6. Infrastructure should be model-independent.**

The memory layer should not be permanently tied to a particular LLM or AI application.

**7. The architecture should remain extensible.**

Additional storage backends, retrieval mechanisms, integrations and memory-management strategies should be possible without redesigning the entire system.

---

## 17. Contributing

AIM is an actively developing project.

Contributions, discussions, suggestions and technical feedback are welcome.

Potential areas of contribution include:

- Memory architecture and data modelling.
- Retrieval algorithms.
- Storage optimization.
- Security and access control.
- AI-agent integrations.
- Testing and reliability.
- Documentation.

Before proposing significant architectural changes, review the existing project documentation and architecture decisions.

---

## 18. License

AIM is distributed under the MIT License.

See the repository's license information for details.

---

## 19. Project Information

**Project:** AIM — AI Intelligent Memory  
**Repository:** https://github.com/Smit-Kamatnurkar/AIM  
**Language:** Python  
**Current Version:** 0.1.0-dev  
**Development Stage:** Pre-Alpha  
**License:** MIT

---

<p align="center">
  <strong>AIM — Building the memory infrastructure for more persistent and context-aware AI systems.</strong>
</p>
