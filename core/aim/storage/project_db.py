from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

import aiosqlite

from core.aim.storage.pool import ConnectionPool, get_project_pool_manager

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)


SCHEMA_DDL = (
    "-- Enable foreign keys and WAL mode\n"
    "PRAGMA foreign_keys = ON;\n"
    "PRAGMA journal_mode = WAL;\n\n"
    "-- Agents\n"
    "CREATE TABLE IF NOT EXISTS agents (\n"
    "    agent_id TEXT PRIMARY KEY NOT NULL,\n"
    "    project_id TEXT NOT NULL,\n"
    "    name TEXT NOT NULL,\n"
    "    description TEXT,\n"
    "    role TEXT,\n"
    "    credential_hash TEXT NOT NULL,\n"
    "    credential_type TEXT NOT NULL,\n"
    "    status TEXT NOT NULL DEFAULT 'active' CHECK "
    "(status IN ('active', 'suspended', 'revoked')),\n"
    "    created_at TEXT NOT NULL DEFAULT (datetime('now')),\n"
    "    last_active_at TEXT,\n"
    "    metadata TEXT NOT NULL DEFAULT '{}',\n"
    "    UNIQUE(project_id, name)\n"
    ");\n\n"
    "CREATE INDEX IF NOT EXISTS idx_agents_project ON agents(project_id);\n"
    "CREATE INDEX IF NOT EXISTS idx_agents_status ON agents(status);\n\n"
    "-- Partitions\n"
    "CREATE TABLE IF NOT EXISTS partitions (\n"
    "    partition_id TEXT PRIMARY KEY NOT NULL,\n"
    "    project_id TEXT NOT NULL,\n"
    "    owner_agent_id TEXT REFERENCES agents(agent_id) ON DELETE SET NULL,\n"
    "    partition_type TEXT NOT NULL CHECK "
    "(partition_type IN ('agent_private', 'project_shared')),\n"
    "    visibility TEXT NOT NULL CHECK "
    "(visibility IN ('agent_private', 'project_shared', 'user_global')),\n"
    "    name TEXT,\n"
    "    description TEXT,\n"
    "    created_at TEXT NOT NULL DEFAULT (datetime('now')),\n"
    "    config TEXT NOT NULL DEFAULT '{}'\n"
    ");\n\n"
    "CREATE UNIQUE INDEX IF NOT EXISTS idx_partitions_unique_private "
    "ON partitions(project_id, owner_agent_id) WHERE owner_agent_id IS NOT NULL;\n"
    "CREATE UNIQUE INDEX IF NOT EXISTS idx_partitions_unique_shared "
    "ON partitions(project_id, partition_type) WHERE partition_type = 'project_shared';\n"
    "CREATE INDEX IF NOT EXISTS idx_partitions_project ON partitions(project_id);\n"
    "CREATE INDEX IF NOT EXISTS idx_partitions_owner ON partitions(owner_agent_id);\n"
    "CREATE INDEX IF NOT EXISTS idx_partitions_type ON partitions(partition_type);\n\n"
    "-- Memories\n"
    "CREATE TABLE IF NOT EXISTS memories (\n"
    "    memory_id TEXT PRIMARY KEY NOT NULL,\n"
    "    project_id TEXT NOT NULL,\n"
    "    partition_id TEXT NOT NULL REFERENCES partitions(partition_id) ON DELETE CASCADE,\n"
    "    owner_agent_id TEXT NOT NULL REFERENCES agents(agent_id) ON DELETE CASCADE,\n"
    "    memory_type TEXT NOT NULL CHECK "
    "(memory_type IN ('working', 'episodic', 'semantic', 'procedural')),\n"
    "    visibility TEXT NOT NULL CHECK "
    "(visibility IN ('agent_private', 'project_shared', 'user_global')),\n"
    "    status TEXT NOT NULL DEFAULT 'active' CHECK "
    "(status IN ('active', 'archived', 'deleted')),\n"
    "    current_version INTEGER NOT NULL DEFAULT 1,\n"
    "    title TEXT,\n"
    "    tags TEXT NOT NULL DEFAULT '[]',\n"
    "    metadata TEXT NOT NULL DEFAULT '{}',\n"
    "    created_at TEXT NOT NULL DEFAULT (datetime('now')),\n"
    "    updated_at TEXT NOT NULL DEFAULT (datetime('now'))\n"
    ");\n\n"
    "CREATE INDEX IF NOT EXISTS idx_memories_project ON memories(project_id);\n"
    "CREATE INDEX IF NOT EXISTS idx_memories_partition ON memories(partition_id);\n"
    "CREATE INDEX IF NOT EXISTS idx_memories_owner ON memories(owner_agent_id);\n"
    "CREATE INDEX IF NOT EXISTS idx_memories_type ON memories(memory_type);\n"
    "CREATE INDEX IF NOT EXISTS idx_memories_visibility ON memories(visibility);\n"
    "CREATE INDEX IF NOT EXISTS idx_memories_status ON memories(status);\n"
    "CREATE INDEX IF NOT EXISTS idx_memories_partition_type "
    "ON memories(partition_id, memory_type);\n\n"
    "-- Memory Versions\n"
    "CREATE TABLE IF NOT EXISTS memory_versions (\n"
    "    version_id TEXT PRIMARY KEY NOT NULL,\n"
    "    memory_id TEXT NOT NULL REFERENCES memories(memory_id) ON DELETE CASCADE,\n"
    "    version_number INTEGER NOT NULL,\n"
    "    content TEXT NOT NULL,\n"
    "    content_hash TEXT NOT NULL,\n"
    "    change_reason TEXT,\n"
    "    created_by TEXT NOT NULL REFERENCES agents(agent_id),\n"
    "    created_at TEXT NOT NULL DEFAULT (datetime('now')),\n"
    "    metadata TEXT NOT NULL DEFAULT '{}',\n"
    "    UNIQUE(memory_id, version_number)\n"
    ");\n\n"
    "CREATE INDEX IF NOT EXISTS idx_memory_versions_memory "
    "ON memory_versions(memory_id);\n"
    "CREATE INDEX IF NOT EXISTS idx_memory_versions_created_by "
    "ON memory_versions(created_by);\n"
    "CREATE INDEX IF NOT EXISTS idx_memory_versions_created_at "
    "ON memory_versions(created_at);\n\n"
    "-- Access Policies\n"
    "CREATE TABLE IF NOT EXISTS access_policies (\n"
    "    policy_id TEXT PRIMARY KEY NOT NULL,\n"
    "    project_id TEXT NOT NULL,\n"
    "    agent_id TEXT NOT NULL REFERENCES agents(agent_id) ON DELETE CASCADE,\n"
    "    partition_id TEXT REFERENCES partitions(partition_id) ON DELETE CASCADE,\n"
    "    capabilities TEXT NOT NULL,\n"
    "    granted_by TEXT NOT NULL REFERENCES agents(agent_id),\n"
    "    granted_at TEXT NOT NULL DEFAULT (datetime('now')),\n"
    "    expires_at TEXT,\n"
    "    metadata TEXT NOT NULL DEFAULT '{}',\n"
    "    UNIQUE(project_id, agent_id, partition_id)\n"
    ");\n\n"
    "CREATE INDEX IF NOT EXISTS idx_policies_project ON access_policies(project_id);\n"
    "CREATE INDEX IF NOT EXISTS idx_policies_agent ON access_policies(agent_id);\n"
    "CREATE INDEX IF NOT EXISTS idx_policies_partition ON access_policies(partition_id);\n\n"
    "-- Audit Events\n"
    "CREATE TABLE IF NOT EXISTS audit_events (\n"
    "    event_id TEXT PRIMARY KEY NOT NULL,\n"
    "    project_id TEXT NOT NULL,\n"
    "    actor_id TEXT NOT NULL REFERENCES agents(agent_id),\n"
    "    operation TEXT NOT NULL,\n"
    "    target_type TEXT NOT NULL,\n"
    "    target_id TEXT NOT NULL,\n"
    "    result TEXT NOT NULL CHECK "
    "(result IN ('success', 'failure', 'denied')),\n"
    "    expected_version INTEGER,\n"
    "    actual_version INTEGER,\n"
    "    error_message TEXT,\n"
    "    request_metadata TEXT NOT NULL DEFAULT '{}',\n"
    "    response_metadata TEXT NOT NULL DEFAULT '{}',\n"
    "    timestamp TEXT NOT NULL DEFAULT (datetime('now')),\n"
    "    correlation_id TEXT,\n"
    "    previous_hash TEXT,\n"
    "    event_hash TEXT,\n"
    "    sequence_number INTEGER\n"
    ");\n\n"
    "CREATE INDEX IF NOT EXISTS idx_audit_project ON audit_events(project_id);\n"
    "CREATE INDEX IF NOT EXISTS idx_audit_actor ON audit_events(actor_id);\n"
    "CREATE INDEX IF NOT EXISTS idx_audit_target ON audit_events(target_type, target_id);\n"
    "CREATE INDEX IF NOT EXISTS idx_audit_timestamp ON audit_events(timestamp);\n"
    "CREATE INDEX IF NOT EXISTS idx_audit_project_timestamp "
    "ON audit_events(project_id, timestamp);\n"
    "CREATE INDEX IF NOT EXISTS idx_audit_sequence ON audit_events(project_id, sequence_number);\n\n"
    "-- Context Snapshots\n"
    "CREATE TABLE IF NOT EXISTS context_snapshots (\n"
    "    context_id TEXT PRIMARY KEY NOT NULL,\n"
    "    project_id TEXT NOT NULL,\n"
    "    requesting_agent_id TEXT NOT NULL REFERENCES agents(agent_id),\n"
    "    request_description TEXT,\n"
    "    retrieval_params TEXT NOT NULL,\n"
    "    included_memory_versions TEXT NOT NULL,\n"
    "    warnings TEXT NOT NULL DEFAULT '[]',\n"
    "    token_estimate INTEGER,\n"
    "    created_at TEXT NOT NULL DEFAULT (datetime('now')),\n"
    "    expires_at TEXT\n"
    ");\n\n"
    "CREATE INDEX IF NOT EXISTS idx_context_project ON context_snapshots(project_id);\n"
    "CREATE INDEX IF NOT EXISTS idx_context_agent ON context_snapshots(requesting_agent_id);\n"
    "CREATE INDEX IF NOT EXISTS idx_context_created_at ON context_snapshots(created_at);\n\n"
    "-- Memory Sources\n"
    "CREATE TABLE IF NOT EXISTS memory_sources (\n"
    "    source_id TEXT PRIMARY KEY NOT NULL,\n"
    "    memory_id TEXT NOT NULL REFERENCES memories(memory_id) ON DELETE CASCADE,\n"
    "    source_type TEXT NOT NULL CHECK "
    "(source_type IN ('user_input', 'agent_generation', 'tool_output', "
    "'external_api', 'publication', 'restoration')),\n"
    "    source_agent_id TEXT REFERENCES agents(agent_id) ON DELETE SET NULL,\n"
    "    source_reference TEXT,\n"
    "    source_metadata TEXT NOT NULL DEFAULT '{}',\n"
    "    created_at TEXT NOT NULL DEFAULT (datetime('now'))\n"
    ");\n\n"
    "CREATE INDEX IF NOT EXISTS idx_sources_memory ON memory_sources(memory_id);\n"
    "CREATE INDEX IF NOT EXISTS idx_sources_agent ON memory_sources(source_agent_id);\n\n"
    "-- FTS5 Virtual Table for Full-Text Search\n"
    "CREATE VIRTUAL TABLE IF NOT EXISTS memory_fts USING fts5(\n"
    "    memory_id UNINDEXED,\n"
    "    version_id UNINDEXED,\n"
    "    project_id UNINDEXED,\n"
    "    partition_id UNINDEXED,\n"
    "    content_text,\n"
    "    title,\n"
    "    tags\n"
    ");\n\n"
    "-- Triggers to maintain FTS index\n"
    "CREATE TRIGGER IF NOT EXISTS memory_versions_ai AFTER INSERT ON memory_versions BEGIN\n"
    "    INSERT INTO memory_fts (memory_id, version_id, project_id,\n"
    "                           partition_id, content_text, title, tags)\n"
    "    SELECT\n"
    "        m.memory_id,\n"
    "        NEW.version_id,\n"
    "        m.project_id,\n"
    "        m.partition_id,\n"
    "        NEW.content,\n"
    "        m.title,\n"
    "        m.tags\n"
    "    FROM memories m WHERE m.memory_id = NEW.memory_id;\n"
    "END;\n\n"
    "CREATE TRIGGER IF NOT EXISTS memory_versions_ad AFTER DELETE ON memory_versions BEGIN\n"
    "    INSERT INTO memory_fts(memory_fts, memory_id, version_id, project_id,\n"
    "                        partition_id, content_text, title, tags)\n"
    "    VALUES ('delete', OLD.memory_id, OLD.version_id, OLD.project_id, OLD.partition_id, '', '', '');\n"
    "END;\n\n"
    "CREATE TRIGGER IF NOT EXISTS memory_versions_au AFTER UPDATE ON memory_versions BEGIN\n"
    "    INSERT INTO memory_fts(memory_fts, memory_id, version_id, project_id,\n"
    "                        partition_id, content_text, title, tags)\n"
    "    VALUES ('delete', OLD.memory_id, OLD.version_id, OLD.project_id, OLD.partition_id, '', '', '');\n"
    "    INSERT INTO memory_fts (memory_id, version_id, project_id,\n"
    "                           partition_id, content_text, title, tags)\n"
    "    SELECT\n"
    "        m.memory_id,\n"
    "        NEW.version_id,\n"
    "        m.project_id,\n"
    "        m.partition_id,\n"
    "        NEW.content,\n"
    "        m.title,\n"
    "        m.tags\n"
    "    FROM memories m WHERE m.memory_id = NEW.memory_id;\n"
    "END;"
)


class ProjectDatabase:
    """Project database operations."""

    def __init__(self, project_id: str) -> None:
        self.project_id = project_id
        self._pool: ConnectionPool | None = None

    async def _get_pool(self) -> ConnectionPool:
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

    async def execute(self, query: str, params: tuple[Any, ...] = ()) -> aiosqlite.Cursor:
        """Execute a query and return cursor."""
        pool = await self._get_pool()
        async with pool.acquire() as conn:
            cursor = await conn.execute(query, params)
            await conn.commit()
            return cursor

    async def fetchone(self, query: str, params: tuple[Any, ...] = ()) -> aiosqlite.Row | None:
        """Execute query and fetch one row."""
        pool = await self._get_pool()
        async with pool.acquire() as conn:
            cursor = await conn.execute(query, params)
            return await cursor.fetchone()

    async def fetchall(self, query: str, params: tuple[Any, ...] = ()) -> list[aiosqlite.Row]:
        """Execute query and fetch all rows."""
        pool = await self._get_pool()
        async with pool.acquire() as conn:
            cursor = await conn.execute(query, params)
            rows = await cursor.fetchall()
            return list(rows)

    async def executemany(self, query: str, params_list: list[tuple[Any, ...]]) -> None:
        """Execute many queries."""
        pool = await self._get_pool()
        async with pool.acquire() as conn:
            await conn.executemany(query, params_list)
            await conn.commit()

    @property
    def pool(self) -> ConnectionPool | None:
        return self._pool
