from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import aiosqlite

from core.aim.storage.pool import get_project_pool_manager

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)


SCHEMA_DDL = """
-- Enable foreign keys and WAL mode
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

-- Agents
CREATE TABLE IF NOT EXISTS agents (
    agent_id TEXT PRIMARY KEY NOT NULL,
    project_id TEXT NOT NULL,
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

CREATE INDEX IF NOT EXISTS idx_agents_project ON agents(project_id);
CREATE INDEX IF NOT EXISTS idx_agents_status ON agents(status);

-- Partitions
CREATE TABLE IF NOT EXISTS partitions (
    partition_id TEXT PRIMARY KEY NOT NULL,
    project_id TEXT NOT NULL,
    owner_agent_id TEXT REFERENCES agents(agent_id) ON DELETE SET NULL,
    partition_type TEXT NOT NULL CHECK (partition_type IN ('agent_private', 'project_shared')),
    visibility TEXT NOT NULL CHECK (visibility IN ('agent_private', 'project_shared', 'user_global')),
    name TEXT,
    description TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    config TEXT NOT NULL DEFAULT '{}'
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_partitions_unique_private ON partitions(project_id, owner_agent_id) WHERE owner_agent_id IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS idx_partitions_unique_shared ON partitions(project_id, partition_type) WHERE partition_type = 'project_shared';
CREATE INDEX IF NOT EXISTS idx_partitions_project ON partitions(project_id);
CREATE INDEX IF NOT EXISTS idx_partitions_owner ON partitions(owner_agent_id);
CREATE INDEX IF NOT EXISTS idx_partitions_type ON partitions(partition_type);

-- Memories
CREATE TABLE IF NOT EXISTS memories (
    memory_id TEXT PRIMARY KEY NOT NULL,
    project_id TEXT NOT NULL,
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

CREATE INDEX IF NOT EXISTS idx_memories_project ON memories(project_id);
CREATE INDEX IF NOT EXISTS idx_memories_partition ON memories(partition_id);
CREATE INDEX IF NOT EXISTS idx_memories_owner ON memories(owner_agent_id);
CREATE INDEX IF NOT EXISTS idx_memories_type ON memories(memory_type);
CREATE INDEX IF NOT EXISTS idx_memories_visibility ON memories(visibility);
CREATE INDEX IF NOT EXISTS idx_memories_status ON memories(status);
CREATE INDEX IF NOT EXISTS idx_memories_partition_type ON memories(partition_id, memory_type);

-- Memory Versions
CREATE TABLE IF NOT EXISTS memory_versions (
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

CREATE INDEX IF NOT EXISTS idx_memory_versions_memory ON memory_versions(memory_id);
CREATE INDEX IF NOT EXISTS idx_memory_versions_created_by ON memory_versions(created_by);
CREATE INDEX IF NOT EXISTS idx_memory_versions_created_at ON memory_versions(created_at);

-- Access Policies
CREATE TABLE IF NOT EXISTS access_policies (
    policy_id TEXT PRIMARY KEY NOT NULL,
    project_id TEXT NOT NULL,
    agent_id TEXT NOT NULL REFERENCES agents(agent_id) ON DELETE CASCADE,
    partition_id TEXT REFERENCES partitions(partition_id) ON DELETE CASCADE,
    capabilities TEXT NOT NULL,
    granted_by TEXT NOT NULL REFERENCES agents(agent_id),
    granted_at TEXT NOT NULL DEFAULT (datetime('now')),
    expires_at TEXT,
    metadata TEXT NOT NULL DEFAULT '{}',
    UNIQUE(project_id, agent_id, partition_id)
);

CREATE INDEX IF NOT EXISTS idx_policies_project ON access_policies(project_id);
CREATE INDEX IF NOT EXISTS idx_policies_agent ON access_policies(agent_id);
CREATE INDEX IF NOT EXISTS idx_policies_partition ON access_policies(partition_id);

-- Audit Events
CREATE TABLE IF NOT EXISTS audit_events (
    event_id TEXT PRIMARY KEY NOT NULL,
    project_id TEXT NOT NULL,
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

CREATE INDEX IF NOT EXISTS idx_audit_project ON audit_events(project_id);
CREATE INDEX IF NOT EXISTS idx_audit_actor ON audit_events(actor_id);
CREATE INDEX IF NOT EXISTS idx_audit_target ON audit_events(target_type, target_id);
CREATE INDEX IF NOT EXISTS idx_audit_timestamp ON audit_events(timestamp);
CREATE INDEX IF NOT EXISTS idx_audit_project_timestamp ON audit_events(project_id, timestamp);

-- Context Snapshots
CREATE TABLE IF NOT EXISTS context_snapshots (
    context_id TEXT PRIMARY KEY NOT NULL,
    project_id TEXT NOT NULL,
    requesting_agent_id TEXT NOT NULL REFERENCES agents(agent_id),
    request_description TEXT,
    retrieval_params TEXT NOT NULL,
    included_memory_versions TEXT NOT NULL,
    warnings TEXT NOT NULL DEFAULT '[]',
    token_estimate INTEGER,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    expires_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_context_project ON context_snapshots(project_id);
CREATE INDEX IF NOT EXISTS idx_context_agent ON context_snapshots(requesting_agent_id);
CREATE INDEX IF NOT EXISTS idx_context_created_at ON context_snapshots(created_at);

-- Memory Sources
CREATE TABLE IF NOT EXISTS memory_sources (
    source_id TEXT PRIMARY KEY NOT NULL,
    memory_id TEXT NOT NULL REFERENCES memories(memory_id) ON DELETE CASCADE,
    source_type TEXT NOT NULL CHECK (source_type IN ('user_input', 'agent_generation', 'tool_output', 'external_api', 'publication', 'restoration')),
    source_agent_id TEXT REFERENCES agents(agent_id) ON DELETE SET NULL,
    source_reference TEXT,
    source_metadata TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_sources_memory ON memory_sources(memory_id);
CREATE INDEX IF NOT EXISTS idx_sources_agent ON memory_sources(source_agent_id);

-- FTS5 Virtual Table for Full-Text Search
CREATE VIRTUAL TABLE IF NOT EXISTS memory_fts USING fts5(
    memory_id UNINDEXED,
    version_id UNINDEXED,
    project_id UNINDEXED,
    partition_id UNINDEXED,
    content_text,
    title,
    tags
);

-- Triggers to maintain FTS index
CREATE TRIGGER IF NOT EXISTS memory_versions_ai AFTER INSERT ON memory_versions BEGIN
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

CREATE TRIGGER IF NOT EXISTS memory_versions_ad AFTER DELETE ON memory_versions BEGIN
    INSERT INTO memory_fts(memory_fts, rowid, memory_id, version_id, project_id, partition_id, content_text, title, tags)
    VALUES ('delete', OLD.rowid, '', '', '', '', '', '');
END;

CREATE TRIGGER IF NOT EXISTS memory_versions_au AFTER UPDATE ON memory_versions BEGIN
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
"""


class ProjectDatabase:
    """Project database operations."""

    def __init__(self, project_id: str) -> None:
        self.project_id = project_id
        self._pool = None

    async def _get_pool(self):
        if self._pool is None:
            manager = get_project_pool_manager()
            self._pool = await manager.get_pool(self.project_id)
        return self._pool

    async def initialize(self) -> None:
        """Initialize project database schema."""
        pool = await self._get_pool()
        async with pool.acquire() as conn:
            await conn.executescript(SCHEMA_DDL)
            await conn.commit()
        logger.info("Project database initialized", extra={"project_id": self.project_id})

    async def execute(self, query: str, params: tuple = ()) -> aiosqlite.Cursor:
        """Execute a query and return cursor."""
        pool = await self._get_pool()
        async with pool.acquire() as conn:
            cursor = await conn.execute(query, params)
            await conn.commit()
            return cursor

    async def fetchone(self, query: str, params: tuple = ()) -> aiosqlite.Row | None:
        """Execute query and fetch one row."""
        pool = await self._get_pool()
        async with pool.acquire() as conn:
            cursor = await conn.execute(query, params)
            return await cursor.fetchone()

    async def fetchall(self, query: str, params: tuple = ()) -> list[aiosqlite.Row]:
        """Execute query and fetch all rows."""
        pool = await self._get_pool()
        async with pool.acquire() as conn:
            cursor = await conn.execute(query, params)
            return await cursor.fetchall()

    async def executemany(self, query: str, params_list: list[tuple]) -> None:
        """Execute many queries."""
        pool = await self._get_pool()
        async with pool.acquire() as conn:
            await conn.executemany(query, params_list)
            await conn.commit()

    @property
    def pool(self):
        return self._pool
