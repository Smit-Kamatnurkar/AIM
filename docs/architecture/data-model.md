# AIM Data Model and Database Schema

## Entity Relationship Overview

```
┌─────────────┐       ┌─────────────┐       ┌─────────────┐
│   Project   │───────│    Agent    │───────│  Partition  │
└─────────────┘       └─────────────┘       └─────────────┘
       │                     │                     │
       │                     │                     │
       ▼                     ▼                     ▼
┌─────────────┐       ┌─────────────┐       ┌─────────────┐
│    Memory   │◀──────│MemoryVersion│       │AccessPolicy │
└─────────────┘       └─────────────┘       └─────────────┘
       │
       │
       ▼
┌─────────────┐       ┌─────────────┐       ┌─────────────┐
│AuditEvent   │       │ContextSnap- │       │IndexEntry   │
│             │       │   shot      │       │             │
└─────────────┘       └─────────────┘       └─────────────┘
```

## Core Entities

### Project
Represents an isolated workspace with its own memory namespace.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| project_id | UUID | PK, NOT NULL | Unique identifier |
| name | VARCHAR(255) | NOT NULL, UNIQUE | Human-readable name |
| description | TEXT | | Project description |
| status | VARCHAR(50) | NOT NULL, DEFAULT 'active' | active, archived, deleted |
| created_at | TIMESTAMP | NOT NULL, DEFAULT now() | Creation timestamp |
| updated_at | TIMESTAMP | NOT NULL, DEFAULT now() | Last modification |
| config | JSONB | DEFAULT '{}' | Project-level configuration |

**Indexes**: Unique on name, index on status

### Agent
Represents a registered AI agent within a project.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| agent_id | UUID | PK, NOT NULL | Unique identifier |
| project_id | UUID | FK→Project, NOT NULL | Owning project |
| name | VARCHAR(255) | NOT NULL | Agent name within project |
| description | TEXT | | Agent description |
| role | VARCHAR(100) | | Agent role (coder, researcher, planner, etc.) |
| credential_hash | VARCHAR(255) | NOT NULL | Hashed credential reference |
| credential_type | VARCHAR(50) | NOT NULL | api_key, jwt, mtlS, etc. |
| status | VARCHAR(50) | NOT NULL, DEFAULT 'active' | active, suspended, revoked |
| created_at | TIMESTAMP | NOT NULL, DEFAULT now() | Registration timestamp |
| last_active_at | TIMESTAMP | | Last activity timestamp |
| metadata | JSONB | DEFAULT '{}' | Extensible metadata |

**Constraints**: Unique(project_id, name)
**Indexes**: FK on project_id, index on status

### Partition
Logical memory space within a project. Two types: agent_private and project_shared.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| partition_id | UUID | PK, NOT NULL | Unique identifier |
| project_id | UUID | FK→Project, NOT NULL | Owning project |
| owner_agent_id | UUID | FK→Agent, NULLABLE | Owning agent (NULL for shared) |
| partition_type | VARCHAR(50) | NOT NULL | agent_private, project_shared |
| visibility | VARCHAR(50) | NOT NULL | agent_private, project_shared, user_global |
| name | VARCHAR(255) | | Partition name |
| description | TEXT | | Partition description |
| created_at | TIMESTAMP | NOT NULL, DEFAULT now() | Creation timestamp |
| config | JSONB | DEFAULT '{}' | Partition configuration |

**Constraints**: 
- Unique(project_id, owner_agent_id) WHERE owner_agent_id IS NOT NULL
- Unique(project_id, partition_type) WHERE partition_type = 'project_shared'
**Indexes**: FK on project_id, FK on owner_agent_id, index on partition_type

### Memory
A logical memory record with versioning.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| memory_id | UUID | PK, NOT NULL | Unique identifier |
| project_id | UUID | FK→Project, NOT NULL | Owning project |
| partition_id | UUID | FK→Partition, NOT NULL | Owning partition |
| owner_agent_id | UUID | FK→Agent, NOT NULL | Creating agent |
| memory_type | VARCHAR(50) | NOT NULL | working, episodic, semantic, procedural |
| visibility | VARCHAR(50) | NOT NULL | agent_private, project_shared, user_global |
| status | VARCHAR(50) | NOT NULL, DEFAULT 'active' | active, archived, deleted |
| current_version | INTEGER | NOT NULL, DEFAULT 1 | Latest version number |
| title | VARCHAR(500) | | Memory title/summary |
| tags | JSONB | DEFAULT '[]' | Structured tags |
| metadata | JSONB | DEFAULT '{}' | Extensible metadata |
| created_at | TIMESTAMP | NOT NULL, DEFAULT now() | Creation timestamp |
| updated_at | TIMESTAMP | NOT NULL, DEFAULT now() | Last modification |

**Indexes**: FK on project_id, partition_id, owner_agent_id; index on memory_type, visibility, status; composite index on (partition_id, memory_type)

### MemoryVersion
Immutable version of a memory record.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| version_id | UUID | PK, NOT NULL | Unique identifier |
| memory_id | UUID | FK→Memory, NOT NULL | Parent memory |
| version_number | INTEGER | NOT NULL | Sequential version (1, 2, 3...) |
| content | TEXT | NOT NULL | Memory content (markdown, JSON, text) |
| content_hash | VARCHAR(64) | NOT NULL | SHA-256 of content for integrity |
| change_reason | VARCHAR(500) | | Reason for change |
| created_by | UUID | FK→Agent, NOT NULL | Agent that created version |
| created_at | TIMESTAMP | NOT NULL, DEFAULT now() | Version timestamp |
| metadata | JSONB | DEFAULT '{}' | Version-specific metadata |

**Constraints**: Unique(memory_id, version_number)
**Indexes**: FK on memory_id, created_by; index on created_at

### AccessPolicy
Capability-based permissions for agents on partitions.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| policy_id | UUID | PK, NOT NULL | Unique identifier |
| project_id | UUID | FK→Project, NOT NULL | Project scope |
| agent_id | UUID | FK→Agent, NOT NULL | Target agent |
| partition_id | UUID | FK→Partition, NULLABLE | Partition scope (NULL = project-wide) |
| capabilities | JSONB | NOT NULL | Array of capability strings |
| granted_by | UUID | FK→Agent, NOT NULL | Granting agent/admin |
| granted_at | TIMESTAMP | NOT NULL, DEFAULT now() | Grant timestamp |
| expires_at | TIMESTAMP | NULLABLE | Optional expiration |
| metadata | JSONB | DEFAULT '{}' | Policy metadata |

**Capabilities**: READ, WRITE, PUBLISH, ARCHIVE, DELETE, ADMINISTER, MANAGE_POLICIES

**Constraints**: Unique(project_id, agent_id, partition_id) WHERE partition_id IS NOT NULL
**Indexes**: FK on project_id, agent_id, partition_id; index on capabilities (GIN)

### AuditEvent
Immutable record of all operations.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| event_id | UUID | PK, NOT NULL | Unique identifier |
| project_id | UUID | FK→Project, NOT NULL | Project scope |
| actor_id | UUID | FK→Agent, NOT NULL | Acting agent |
| operation | VARCHAR(100) | NOT NULL | Operation type |
| target_type | VARCHAR(50) | NOT NULL | memory, partition, agent, policy, project |
| target_id | UUID | NOT NULL | Target entity ID |
| result | VARCHAR(50) | NOT NULL | success, failure, denied |
| expected_version | INTEGER | | For optimistic concurrency |
| actual_version | INTEGER | | Version at time of operation |
| error_message | TEXT | | Error details if failed |
| request_metadata | JSONB | DEFAULT '{}' | Request context |
| response_metadata | JSONB | DEFAULT '{}' | Response context |
| timestamp | TIMESTAMP | NOT NULL, DEFAULT now() | Event timestamp |
| correlation_id | UUID | | For tracing related operations |

**Indexes**: FK on project_id, actor_id; index on target_type, target_id; index on timestamp; composite on (project_id, timestamp)

### ContextSnapshot
Reproducible context constructed for an agent.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| context_id | UUID | PK, NOT NULL | Unique identifier |
| project_id | UUID | FK→Project, NOT NULL | Project scope |
| requesting_agent_id | UUID | FK→Agent, NOT NULL | Requesting agent |
| request_description | TEXT | | Natural language query/task |
| retrieval_params | JSONB | NOT NULL | Parameters used for retrieval |
| included_memory_versions | JSONB | NOT NULL | Array of {memory_id, version_id, rank} |
| warnings | JSONB | DEFAULT '[]' | Conflict/staleness warnings |
| token_estimate | INTEGER | | Estimated token count |
| created_at | TIMESTAMP | NOT NULL, DEFAULT now() | Creation timestamp |
| expires_at | TIMESTAMP | | Optional TTL |

**Indexes**: FK on project_id, requesting_agent_id; index on created_at

### MemorySource
Provenance and origin tracking for memories.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| source_id | UUID | PK, NOT NULL | Unique identifier |
| memory_id | UUID | FK→Memory, NOT NULL | Associated memory |
| source_type | VARCHAR(50) | NOT NULL | user_input, agent_generation, tool_output, external_api, publication, restoration |
| source_agent_id | UUID | FK→Agent, NULLABLE | Originating agent |
| source_reference | VARCHAR(500) | | External reference (URL, file, etc.) |
| source_metadata | JSONB | DEFAULT '{}' | Source-specific details |
| created_at | TIMESTAMP | NOT NULL, DEFAULT now() | Timestamp |

**Indexes**: FK on memory_id, source_agent_id

### IndexEntry
Full-text and semantic search index entries.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| entry_id | UUID | PK, NOT NULL | Unique identifier |
| project_id | UUID | FK→Project, NOT NULL | Project scope |
| memory_id | UUID | FK→Memory, NOT NULL | Indexed memory |
| version_id | UUID | FK→MemoryVersion, NOT NULL | Indexed version |
| content_text | TEXT | NOT NULL | Indexed text content |
| content_hash | VARCHAR(64) | NOT NULL | SHA-256 of indexed content |
| embedding | BLOB | NULLABLE | Vector embedding (optional) |
| embedding_model | VARCHAR(100) | | Model used for embedding |
| indexed_at | TIMESTAMP | NOT NULL, DEFAULT now() | Index timestamp |

**Indexes**: FK on project_id, memory_id, version_id; FTS5 virtual table on content_text; vector index on embedding (future)

## SQLite Schema (DDL)

```sql
-- Enable foreign keys and WAL mode
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

-- Projects
CREATE TABLE projects (
    project_id TEXT PRIMARY KEY NOT NULL,
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'archived', 'deleted')),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    config TEXT NOT NULL DEFAULT '{}'
);

CREATE INDEX idx_projects_status ON projects(status);

-- Agents
CREATE TABLE agents (
    agent_id TEXT PRIMARY KEY NOT NULL,
    project_id TEXT NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    description TEXT,
    role TEXT,
    credential_hash TEXT NOT NULL,
    credential_type TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'suspended', 'revoked')),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    last_active_at TEXT,
    metadata TEXT NOT NULL DEFAULT '{}',
    UNIQUE(project_id, name)
);

CREATE INDEX idx_agents_project ON agents(project_id);
CREATE INDEX idx_agents_status ON agents(status);

-- Partitions
CREATE TABLE partitions (
    partition_id TEXT PRIMARY KEY NOT NULL,
    project_id TEXT NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
    owner_agent_id TEXT REFERENCES agents(agent_id) ON DELETE SET NULL,
    partition_type TEXT NOT NULL CHECK (partition_type IN ('agent_private', 'project_shared')),
    visibility TEXT NOT NULL CHECK (visibility IN ('agent_private', 'project_shared', 'user_global')),
    name TEXT,
    description TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    config TEXT NOT NULL DEFAULT '{}'
);

CREATE UNIQUE INDEX idx_partitions_unique_private ON partitions(project_id, owner_agent_id) WHERE owner_agent_id IS NOT NULL;
CREATE UNIQUE INDEX idx_partitions_unique_shared ON partitions(project_id, partition_type) WHERE partition_type = 'project_shared';
CREATE INDEX idx_partitions_project ON partitions(project_id);
CREATE INDEX idx_partitions_owner ON partitions(owner_agent_id);
CREATE INDEX idx_partitions_type ON partitions(partition_type);

-- Memories
CREATE TABLE memories (
    memory_id TEXT PRIMARY KEY NOT NULL,
    project_id TEXT NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
    partition_id TEXT NOT NULL REFERENCES partitions(partition_id) ON DELETE CASCADE,
    owner_agent_id TEXT NOT NULL REFERENCES agents(agent_id) ON DELETE CASCADE,
    memory_type TEXT NOT NULL CHECK (memory_type IN ('working', 'episodic', 'semantic', 'procedural')),
    visibility TEXT NOT NULL CHECK (visibility IN ('agent_private', 'project_shared', 'user_global')),
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'archived', 'deleted')),
    current_version INTEGER NOT NULL DEFAULT 1,
    title TEXT,
    tags TEXT NOT NULL DEFAULT '[]',
    metadata TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_memories_project ON memories(project_id);
CREATE INDEX idx_memories_partition ON memories(partition_id);
CREATE INDEX idx_memories_owner ON memories(owner_agent_id);
CREATE INDEX idx_memories_type ON memories(memory_type);
CREATE INDEX idx_memories_visibility ON memories(visibility);
CREATE INDEX idx_memories_status ON memories(status);
CREATE INDEX idx_memories_partition_type ON memories(partition_id, memory_type);

-- Memory Versions
CREATE TABLE memory_versions (
    version_id TEXT PRIMARY KEY NOT NULL,
    memory_id TEXT NOT NULL REFERENCES memories(memory_id) ON DELETE CASCADE,
    version_number INTEGER NOT NULL,
    content TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    change_reason TEXT,
    created_by TEXT NOT NULL REFERENCES agents(agent_id),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    metadata TEXT NOT NULL DEFAULT '{}',
    UNIQUE(memory_id, version_number)
);

CREATE INDEX idx_memory_versions_memory ON memory_versions(memory_id);
CREATE INDEX idx_memory_versions_created_by ON memory_versions(created_by);
CREATE INDEX idx_memory_versions_created_at ON memory_versions(created_at);

-- Access Policies
CREATE TABLE access_policies (
    policy_id TEXT PRIMARY KEY NOT NULL,
    project_id TEXT NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
    agent_id TEXT NOT NULL REFERENCES agents(agent_id) ON DELETE CASCADE,
    partition_id TEXT REFERENCES partitions(partition_id) ON DELETE CASCADE,
    capabilities TEXT NOT NULL, -- JSON array
    granted_by TEXT NOT NULL REFERENCES agents(agent_id),
    granted_at TEXT NOT NULL DEFAULT (datetime('now')),
    expires_at TEXT,
    metadata TEXT NOT NULL DEFAULT '{}',
    UNIQUE(project_id, agent_id, partition_id)
);

CREATE INDEX idx_policies_project ON access_policies(project_id);
CREATE INDEX idx_policies_agent ON access_policies(agent_id);
CREATE INDEX idx_policies_partition ON access_policies(partition_id);

-- Audit Events
CREATE TABLE audit_events (
    event_id TEXT PRIMARY KEY NOT NULL,
    project_id TEXT NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
    actor_id TEXT NOT NULL REFERENCES agents(agent_id),
    operation TEXT NOT NULL,
    target_type TEXT NOT NULL,
    target_id TEXT NOT NULL,
    result TEXT NOT NULL CHECK (result IN ('success', 'failure', 'denied')),
    expected_version INTEGER,
    actual_version INTEGER,
    error_message TEXT,
    request_metadata TEXT NOT NULL DEFAULT '{}',
    response_metadata TEXT NOT NULL DEFAULT '{}',
    timestamp TEXT NOT NULL DEFAULT (datetime('now')),
    correlation_id TEXT
);

CREATE INDEX idx_audit_project ON audit_events(project_id);
CREATE INDEX idx_audit_actor ON audit_events(actor_id);
CREATE INDEX idx_audit_target ON audit_events(target_type, target_id);
CREATE INDEX idx_audit_timestamp ON audit_events(timestamp);
CREATE INDEX idx_audit_project_timestamp ON audit_events(project_id, timestamp);

-- Context Snapshots
CREATE TABLE context_snapshots (
    context_id TEXT PRIMARY KEY NOT NULL,
    project_id TEXT NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
    requesting_agent_id TEXT NOT NULL REFERENCES agents(agent_id),
    request_description TEXT,
    retrieval_params TEXT NOT NULL,
    included_memory_versions TEXT NOT NULL,
    warnings TEXT NOT NULL DEFAULT '[]',
    token_estimate INTEGER,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    expires_at TEXT
);

CREATE INDEX idx_context_project ON context_snapshots(project_id);
CREATE INDEX idx_context_agent ON context_snapshots(requesting_agent_id);
CREATE INDEX idx_context_created_at ON context_snapshots(created_at);

-- Memory Sources
CREATE TABLE memory_sources (
    source_id TEXT PRIMARY KEY NOT NULL,
    memory_id TEXT NOT NULL REFERENCES memories(memory_id) ON DELETE CASCADE,
    source_type TEXT NOT NULL CHECK (source_type IN ('user_input', 'agent_generation', 'tool_output', 'external_api', 'publication', 'restoration')),
    source_agent_id TEXT REFERENCES agents(agent_id) ON DELETE SET NULL,
    source_reference TEXT,
    source_metadata TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_sources_memory ON memory_sources(memory_id);
CREATE INDEX idx_sources_agent ON memory_sources(source_agent_id);

-- FTS5 Virtual Table for Full-Text Search
CREATE VIRTUAL TABLE memory_fts USING fts5(
    memory_id UNINDEXED,
    version_id UNINDEXED,
    project_id UNINDEXED,
    partition_id UNINDEXED,
    content_text,
    title,
    tags,
    content='memory_versions',
    content_rowid='rowid'
);

-- Triggers to maintain FTS index
CREATE TRIGGER memory_versions_ai AFTER INSERT ON memory_versions BEGIN
    INSERT INTO memory_fts (rowid, memory_id, version_id, project_id, partition_id, content_text, title, tags)
    SELECT 
        NEW.rowid,
        m.memory_id,
        NEW.version_id,
        m.project_id,
        m.partition_id,
        NEW.content,
        m.title,
        m.tags
    FROM memories m WHERE m.memory_id = NEW.memory_id;
END;

CREATE TRIGGER memory_versions_ad AFTER DELETE ON memory_versions BEGIN
    INSERT INTO memory_fts(memory_fts, rowid, memory_id, version_id, project_id, partition_id, content_text, title, tags)
    VALUES ('delete', OLD.rowid, '', '', '', '', '', '');
END;

CREATE TRIGGER memory_versions_au AFTER UPDATE ON memory_versions BEGIN
    INSERT INTO memory_fts(memory_fts, rowid, memory_id, version_id, project_id, partition_id, content_text, title, tags)
    VALUES ('delete', OLD.rowid, '', '', '', '', '', '');
    INSERT INTO memory_fts (rowid, memory_id, version_id, project_id, partition_id, content_text, title, tags)
    SELECT 
        NEW.rowid,
        m.memory_id,
        NEW.version_id,
        m.project_id,
        m.partition_id,
        NEW.content,
        m.title,
        m.tags
    FROM memories m WHERE m.memory_id = NEW.memory_id;
END;
```

## Migration Strategy

All schema changes managed via Alembic migrations:
- Each migration is idempotent where possible
- Down migrations provided for rollback capability
- Migration files stored in `core/aim/storage/migrations/`
- Applied automatically on application startup

## Data Integrity Rules

1. **Referential Integrity**: Enforced via FK constraints (ON DELETE CASCADE where appropriate)
2. **Version Immutability**: MemoryVersion rows never updated after insert
3. **Audit Completeness**: Every mutating operation creates audit event before commit
4. **Optimistic Concurrency**: Updates require expected_version matching current_version
5. **Partition Isolation**: Memories can only be accessed via partition permissions
6. **Content Integrity**: content_hash verified on read for MemoryVersion