# AIM — AI Intelligent Memory

**An Adaptive, Persistent and Context-Aware Memory System for AI Agents**

AIM (AI Intelligent Memory) is an extensible memory infrastructure designed to provide AI agents with persistent, structured, searchable and context-aware memory.

Unlike conventional conversational context windows, which primarily rely on temporarily available information, AIM introduces a dedicated memory layer that enables information to be stored, organized, retrieved, updated and managed across interactions.

The project aims to bridge the gap between short-lived conversational context and long-term intelligent memory through a hybrid storage architecture, contextual retrieval, memory versioning, access control and systematic memory management.

---

## Table of Contents

1. [Introduction](#1-introduction)
2. [Project Objectives](#2-project-objectives)
3. [Core Architecture](#3-core-architecture)
4. [System Components](#4-system-components)
5. [Memory Lifecycle](#5-memory-lifecycle)
6. [Storage Architecture](#6-storage-architecture)
7. [Memory Retrieval and Context Assembly](#7-memory-retrieval-and-context-assembly)
8. [Security and Access Control](#8-security-and-access-control)
9. [Technology Stack](#9-technology-stack)
10. [Prerequisites](#10-prerequisites)
11. [Installation and Setup](#11-installation-and-setup)
12. [Initialization](#12-initialization)
13. [Command-Line Interface](#13-command-line-interface)
14. [API, SDK and MCP Integration](#14-api-sdk-and-mcp-integration)
15. [Testing and Validation](#15-testing-and-validation)
16. [Project Structure](#16-project-structure)
17. [Development Status](#17-development-status)
18. [Roadmap](#18-roadmap)
19. [Design Philosophy](#19-design-philosophy)

---

# 1. Introduction

Modern AI systems are capable of processing complex instructions, reasoning over large amounts of information and assisting users across a wide range of tasks. However, maintaining useful information across multiple interactions remains a significant engineering challenge.

Traditional conversational memory approaches often encounter limitations involving:

- Limited context windows.
- Loss of information across sessions.
- Difficulty retrieving relevant historical information.
- Inconsistent or outdated stored information.
- Conflicting memories.
- Lack of structured memory organization.
- Limited control over memory modification and deletion.
- Insufficient transparency regarding memory access and changes.

AIM addresses these challenges by introducing a dedicated memory infrastructure that operates independently of an individual AI model.

The system is designed to function as a persistent memory layer that can be accessed through multiple interfaces, allowing compatible AI agents and applications to interact with a shared memory infrastructure.

The long-term objective is to develop a system capable of maintaining useful information over extended periods while supporting contextual retrieval, controlled updates and adaptive memory management.

# 2. Project Objectives

AIM is designed around the following objectives.

### 2.1 Persistent Memory

Maintain information beyond individual conversations and temporary context windows.

### 2.2 Structured Organization

Organize stored information using projects, agents, partitions, memory records and associated metadata.

### 2.3 Contextual Retrieval

Retrieve information based on relevance rather than relying exclusively on chronological storage or exact keyword matching.

### 2.4 Adaptive Memory Management

Support memory modification, versioning, archival and lifecycle management.

### 2.5 Controlled Access

Provide permission-based access to memory operations and maintain an auditable history of important changes.

### 2.6 Model Independence

Separate the memory infrastructure from individual AI models, allowing different agents and applications to use the same underlying system.

### 2.7 Extensibility

Provide multiple interfaces through which external applications and AI agents can interact with AIM.

---

# 3. Core Architecture

AIM follows a modular architecture consisting of three primary conceptual layers:

1. AIM Core
2. AIMer
3. AIM Interfaces

These layers separate memory infrastructure, memory-management functionality and external interaction mechanisms.

## 3.1 High-Level Architecture

```mermaid
flowchart TB
    U["Users and Applications"]
    A["AI Agents and LLM Applications"]

    subgraph Interfaces["AIM Interfaces"]
        CLI["Command-Line Interface"]
        API["REST API"]
        SDK["Python SDK"]
        MCP["MCP Server"]
    end

    subgraph Management["AIMer"]
        MM["Memory Management"]
        ORG["Memory Organization"]
        RET["Memory Retrieval"]
        CTX["Context Assembly"]
    end

    subgraph Core["AIM Core"]
        REG["Project and Agent Registry"]
        STORE["Storage Engine"]
        VER["Versioning"]
        SEC["Security and Permissions"]
        AUD["Audit System"]
    end

    DB[("SQLite Storage")]
    IDX["FTS5 Search Index"]

    U --> CLI
    A --> API
    A --> SDK
    A --> MCP

    CLI --> MM
    API --> MM
    SDK --> MM
    MCP --> MM

    MM --> ORG
    ORG --> REG
    ORG --> STORE
    RET --> STORE
    RET --> IDX
    CTX --> RET

    STORE --> DB
    STORE --> IDX
    VER --> DB
    SEC --> REG
    AUD --> DB
```

## 3.2 Architectural Principles

The architecture follows several important principles:

- **Separation of concerns:** Storage, memory management and external interfaces remain logically separated.
- **Modularity:** Individual components can evolve without requiring a complete redesign.
- **Persistence:** Memory is maintained independently of individual application sessions.
- **Interoperability:** Different interfaces can access the same underlying memory infrastructure.
- **Security:** Memory operations are subject to explicit permission checks.
- **Extensibility:** Additional retrieval mechanisms, storage backends and integrations can be introduced as the system develops.

---

# 4. System Components

## 4.1 AIM Core

AIM Core provides the foundational infrastructure responsible for persistent storage, data management, permissions and memory operations.

Its responsibilities include:

- Project registration.
- Agent registration.
- Memory storage.
- Partition management.
- Memory versioning.
- Access control.
- Audit logging.
- Database management.
- Search infrastructure.

AIM Core is designed to remain independent of the AI model consuming its memory.

## 4.2 AIMer

AIMer represents the memory-management and orchestration layer.

It is responsible for coordinating memory operations and managing how information is organized and retrieved.

Its conceptual responsibilities include:

- Memory organization.
- Retrieval coordination.
- Context preparation.
- Memory lifecycle management.
- Relevance-based information selection.
- Conflict and staleness detection.

## 4.3 AIM Interfaces

AIM Interfaces provide mechanisms through which external applications and agents can communicate with the memory infrastructure.

The current interface implementations include:

| Interface | Purpose |
|---|---|
| CLI | Direct terminal-based interaction |
| REST API | HTTP-based application integration |
| Python SDK | Programmatic integration with Python applications |
| MCP Server | Integration with compatible Model Context Protocol clients |

---

# 5. Memory Lifecycle

The memory lifecycle describes how information enters AIM, becomes persistent, is retrieved and eventually modified or removed.

```mermaid
flowchart TD
    A["Information Input"]
    B["Memory Processing"]
    C["Validation"]
    D["Memory Classification"]
    E["Persistent Storage"]
    F["Indexing"]
    G["Memory Retrieval"]
    H["Relevance Evaluation"]
    I["Context Assembly"]
    J["AI Agent Consumption"]
    K["Memory Update"]
    L["Version Creation"]
    M["Audit Record"]
    N["Archival or Deletion"]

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

The diagram represents the intended overall lifecycle. Individual stages may be implemented or expanded independently as development progresses.

## 5.1 Memory Formation

Information supplied to the system is processed before being stored.

The objective is to establish structured memory records rather than maintaining an unorganized collection of conversation transcripts.

## 5.2 Memory Organization

Memory records can be associated with projects, agents and partitions.

This provides logical separation between different contexts and applications.

## 5.3 Memory Retrieval

AIM provides full-text retrieval using SQLite FTS5 and BM25-based ranking.

The retrieval infrastructure also incorporates additional weighting mechanisms, including memory-type weighting and recency.

## 5.4 Memory Updating

Memory updates are managed through versioning and optimistic concurrency controls.

This helps prevent unintended overwriting of information when multiple operations interact with the same memory record.

## 5.5 Memory Consolidation

Memory consolidation is a long-term development objective involving the organization and refinement of accumulated information.

Its intended purpose is to reduce unnecessary duplication and improve the usefulness of stored information.

## 5.6 Selective Forgetting

AIM is designed to support controlled memory lifecycle operations, including archival and deletion.

Selective forgetting is an important architectural objective: information should be manageable through explicit operations rather than being permanently retained without control.

---

# 6. Storage Architecture

AIM uses a hybrid SQLite-based storage architecture.

Rather than maintaining every memory record inside a single undifferentiated database, the system separates registry information from project-specific memory storage.

## 6.1 Storage Layout

The current storage layout is organized as follows:

```text
~/.aim/
│
├── registry/
│   └── registry.db
│
├── projects/
│   └── {project_id}/
│       └── memory.db
│
└── cli/
    └── config.json
```

### Registry Database

Location:

```text
~/.aim/registry/registry.db
```

The registry maintains information required to identify and manage projects, agents and associated resources.

### Project Database

Location:

```text
~/.aim/projects/{project_id}/memory.db
```

Each project maintains its own memory database.

This separation provides logical isolation between project-level memory stores.

### CLI Configuration

Location:

```text
~/.aim/cli/config.json
```

The CLI maintains its configuration independently of the underlying project memory databases.

## 6.2 Database Technologies

The storage infrastructure uses:

- SQLite for persistent relational storage.
- WAL mode for improved concurrent database access.
- FTS5 for full-text indexing and retrieval.
- BM25 for relevance-based search ranking.
- Connection pooling for database connection management.
- LRU-based management where applicable.
- Database migrations for schema evolution.

## 6.3 Conceptual Data Organization

The storage model includes entities such as:

- Projects
- Agents
- Partitions
- Memories
- Memory Versions
- Policies
- Audit Records
- Contexts
- Sources

These entities provide the foundation for organizing memory information and managing its lifecycle.

---

# 7. Memory Retrieval and Context Assembly

Retrieval is one of the most important components of AIM.

A persistent memory system is useful only when it can identify and provide the right information at the appropriate time.

## 7.1 Retrieval Pipeline

```mermaid
flowchart TD
    A["Incoming Query"]
    B["Query Processing"]
    C["FTS5 Search"]
    D["BM25 Ranking"]
    E["Type-Based Weighting"]
    F["Recency Weighting"]
    G["Candidate Evaluation"]
    H["Context Selection"]
    I["Token Budget Management"]
    J["Context Snapshot"]
    K["Final Context"]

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

## 7.2 Retrieval Features

The current retrieval infrastructure includes:

- Full-text search.
- BM25 relevance ranking.
- Memory-type weighting.
- Recency-based weighting.
- Context token-budget management.
- Conflict detection.
- Staleness detection.
- Context snapshots.

## 7.3 Context Assembly

Context assembly determines which retrieved memories should be included in a particular interaction.

The pipeline is designed to:

1. Retrieve potentially relevant information.
2. Evaluate relevance and associated metadata.
3. Account for conflicting or stale information.
4. Respect available token budgets.
5. Construct a context representation.
6. Maintain context snapshots for traceability.

This allows AIM to act as an intermediate memory infrastructure between an AI agent and its persistent information store.

---

# 8. Security and Access Control

Security is a foundational component of AIM.

The system incorporates permission-based operations, version management and audit logging to improve the integrity and traceability of memory operations.

## 8.1 Permission System

The current permission model includes:

| Permission | Description |
|---|---|
| READ | Access stored memory |
| WRITE | Create or modify memory |
| ARCHIVE | Archive memory records |
| PUBLISH | Perform authorized publishing operations |
| DELETE | Delete permitted resources |
| ADMINISTER | Perform administrative operations |

Access should be determined by the applicable policies and authorization context.

## 8.2 Audit System

AIM implements a SHA-256 hash-chain-based audit mechanism.

The purpose of this mechanism is to make unauthorized modification of historical audit records detectable.

Conceptually, each audit record incorporates information associated with the preceding record.

```mermaid
flowchart TD
    A["Audit Record 1"]
    B["Audit Record 2"]
    C["Audit Record 3"]
    D["Audit Record 4"]

    A --> B
    B --> C
    C --> D

    A1["Hash 1"]
    B1["Hash 2"]
    C1["Hash 3"]
    D1["Hash 4"]

    A -.-> A1
    B -.-> B1
    C -.-> C1
    D -.-> D1
```

This provides a verifiable chain of audit records, subject to the security of the underlying storage and verification process.

## 8.3 Versioning and Concurrency

AIM incorporates:

- Memory versioning.
- Optimistic locking.
- Controlled updates.
- Audit traceability.

These mechanisms help maintain consistency when memory records are modified.

---

# 9. Technology Stack

The current implementation uses the following technologies.

| Technology | Purpose |
|---|---|
| Python 3.12+ | Primary implementation language |
| FastAPI | REST API infrastructure |
| Pydantic | Data validation and schema management |
| SQLAlchemy | Database abstraction and ORM |
| aiosqlite | Asynchronous SQLite operations |
| SQLite | Persistent storage |
| SQLite FTS5 | Full-text search |
| Argon2 | Password hashing |
| Typer | CLI framework |
| Rich | Terminal presentation |
| Python SDK | Application integration |
| Model Context Protocol | AI-agent integration |
| pytest | Automated testing |
| MyPy | Static type checking |
| Ruff | Linting and code quality |

---

# 10. Prerequisites

Before installing AIM, ensure that the following software is available:

- Python 3.12 or later.
- pip.
- Git.
- A terminal capable of executing Python commands.

Verify the installed versions:

```bash
python3 --version
pip3 --version
git --version
```

---

# 11. Installation and Setup

## 11.1 Clone the Repository

```bash
git clone https://github.com/Smit-Kamatnurkar/AIM---AI-Intelligent-Memory.git
```

Navigate into the project directory:

```bash
cd AIM---AI-Intelligent-Memory
```

## 11.2 Create a Virtual Environment

Creating an isolated Python environment is recommended.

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

## 11.3 Upgrade pip

```bash
python -m pip install --upgrade pip
```

## 11.4 Install AIM

Install the project in editable mode:

```bash
pip install -e .
```

Editable installation allows changes to the local source code to be reflected without reinstalling the package.

---

# 12. Initialization

After installation, verify that the command-line interface is accessible.

```bash
aim --help
```

The command should display the available CLI commands and their descriptions.

For a particular command group, use:

```bash
aim <command> --help
```

For example:

```bash
aim project --help
aim agent --help
aim memory --help
aim partition --help
aim config --help
```

The underlying storage infrastructure uses the AIM home directory:

```text
~/.aim/
```

The registry, project databases and CLI configuration are maintained within this directory.

Refer to the CLI help output for the exact initialization and configuration commands supported by the installed version.

---

# 13. Command-Line Interface

AIM provides a terminal-based interface for interacting with the memory infrastructure.

The CLI is built using Typer and Rich.

It is intended to provide direct access to administrative and memory-management operations without requiring a graphical dashboard.

## 13.1 Available Command Groups

The current CLI implementation includes command groups for:

| Command Group | Responsibility |
|---|---|
| project | Project management |
| agent | Agent management |
| memory | Memory operations |
| partition | Memory partition management |
| config | Configuration management |

## 13.2 Discovering Commands

Display the top-level help:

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

This is the recommended way to discover the exact arguments and supported operations for the installed version.

---

# 14. API, SDK and MCP Integration

AIM is designed to support different application integration methods.

## 14.1 REST API

The REST API provides an HTTP-based interface for applications that need to communicate with AIM.

The API is implemented using FastAPI.

It separates external application communication from the underlying memory infrastructure.

## 14.2 Python SDK

The Python SDK provides a programmatic interface for integrating AIM into Python applications and agent workflows.

It is intended to simplify memory operations for developers who do not want to interact directly with lower-level storage mechanisms.

## 14.3 Model Context Protocol

AIM includes an MCP server implementation.

The purpose of this integration is to allow compatible MCP clients to interact with AIM through the Model Context Protocol.

The MCP server is exposed through the `aim-mcp` entrypoint.

Its exact configuration depends on the MCP client being used.

---

# 15. Testing and Validation

Testing is an essential part of AIM's development process.

The project uses pytest for automated testing and MyPy for static type checking.

## 15.1 Run the Test Suite

From the repository root:

```bash
pytest
```

## 15.2 Run Tests with Detailed Output

```bash
pytest -v
```

## 15.3 Run Static Type Checking

```bash
mypy .
```

## 15.4 Code Quality

Ruff is used for linting and code quality checks.

```bash
ruff check .
```

## 15.5 Test Coverage

Where pytest-cov is installed:

```bash
pytest --cov=core/aim --cov-report=term-missing
```

These commands provide the basic development validation workflow. Refer to the project's dependency configuration for the exact development-tool installation requirements.

---

# 16. Project Structure

The repository follows a modular organization.

```text
AIM/
│
├── apps/
│   ├── api/
│   │   └── REST API application
│   │
│   ├── cli/
│   │   └── Command-line interface
│   │
│   └── mcp/
│       └── MCP server
│
├── core/
│   └── aim/
│       └── Core memory infrastructure
│
├── sdk/
│   └── python/
│       └── Python SDK
│
├── tests/
│   └── Automated test suite
│
├── .gitignore
├── DEVELOPMENT_STATUS.md
├── pyproject.toml
└── README.md
```

The directories are organized around individual application interfaces, shared core functionality and software development resources.

---

# 17. Development Status

AIM is currently under active development.

The foundational infrastructure and several important memory-management mechanisms have been implemented.

## 17.1 Implemented Infrastructure

The following capabilities have been implemented:

- Hybrid SQLite storage architecture.
- Project and agent registry.
- Memory and partition management.
- Database connection management.
- WAL-based database operation.
- FTS5 full-text indexing.
- BM25-based retrieval.
- Type-based and recency-based retrieval weighting.
- Memory versioning.
- Optimistic concurrency controls.
- Permission-based access control.
- SHA-256 hash-chain audit infrastructure.
- Context assembly.
- Token-budget management.
- Conflict and staleness detection.
- Context snapshots.
- REST API.
- CLI.
- Python SDK.
- MCP server.

## 17.2 Current Validation

The latest reported development results include:

| Metric | Result |
|---|---:|
| Automated tests passing | 71 |
| Test coverage | 83% |
| MyPy | Passing |

These figures represent the latest reported validation results and should be refreshed as the implementation evolves.

## 17.3 Remaining Development Work

The following areas require further development and validation:

- Comprehensive end-to-end integration testing.
- Complete memory lifecycle validation.
- Reliability and edge-case testing.
- Security testing.
- Performance benchmarking.
- Documentation expansion.
- Code quality and lint cleanup.
- Release packaging and distribution.
- Public testing and feedback.

A graphical dashboard is not currently part of the completed implementation.

---

# 18. Roadmap

The long-term development direction of AIM is divided into multiple stages.

## Version 1 — Foundational Memory Infrastructure

**Objective:** Establish a functional, persistent and modular memory system.

Primary areas:

- Persistent storage.
- Memory organization.
- Retrieval infrastructure.
- Context assembly.
- Versioning.
- Access control.
- Audit mechanisms.
- CLI and external interfaces.
- Testing and validation.

## Version 2 — Advanced Memory Management

**Objective:** Improve the quality and adaptability of stored information.

Potential areas:

- Advanced memory consolidation.
- Improved conflict resolution.
- Enhanced retrieval ranking.
- Memory deduplication.
- Adaptive memory organization.
- More sophisticated lifecycle management.

## Version 3 — Adaptive and Intelligent Memory

**Objective:** Develop more advanced mechanisms for managing long-term information.

Potential areas:

- Adaptive memory prioritization.
- Improved temporal reasoning.
- Long-term information refinement.
- Advanced contextual associations.
- Continual memory optimization.

## Version 4 — Ecosystem and Interoperability

**Objective:** Establish AIM as a reusable memory infrastructure for different AI applications.

Potential areas:

- Expanded agent integrations.
- Additional SDKs.
- Distributed deployment capabilities.
- Alternative storage backends.
- Advanced synchronization.
- Scalable multi-agent memory management.

The roadmap represents development direction rather than a commitment that these capabilities are already implemented.

---

# 19. Design Philosophy

AIM is built around a fundamental idea:

**An intelligent system should not have to rediscover everything it has already learned or been told.**

Persistent memory should be treated as an independent infrastructure component rather than merely an extension of a conversational context window.

The project therefore focuses on several long-term principles:

- Memory should persist independently of individual sessions.
- Information should be organized rather than accumulated indiscriminately.
- Retrieval should prioritize relevance and context.
- Updates should preserve consistency and traceability.
- Users and applications should retain control over stored information.
- The memory infrastructure should remain independent of individual AI models.
- The system should be extensible enough to support different agents and applications.

AIM is an ongoing attempt to build that infrastructure.

---

**Project:** AIM — AI Intelligent Memory  
**Repository:** https://github.com/Smit-Kamatnurkar/AIM---AI-Intelligent-Memory  
**Status:** Active Development


