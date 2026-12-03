from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from core.aim.exceptions import AuthorizationError, VersionConflictError
from core.aim.utils import SNIPPET_MAX_LENGTH, utc_now

if TYPE_CHECKING:
    from core.aim.storage.project_db import ProjectDatabase


class MemoryBase(BaseModel):
    memory_type: str = Field(..., pattern=r"^(working|episodic|semantic|procedural)$")
    visibility: str = Field(..., pattern=r"^(agent_private|project_shared|user_global)$")
    title: str | None = Field(None, max_length=500)
    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class MemoryCreate(MemoryBase):
    partition_id: str
    content: str


class MemoryUpdate(BaseModel):
    content: str | None = None
    title: str | None = Field(None, max_length=500)
    tags: list[str] | None = None
    metadata: dict[str, Any] | None = None
    change_reason: str | None = None
    expected_version: int


class MemoryVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    version_id: UUID
    memory_id: UUID
    version_number: int
    content: str
    content_hash: str
    change_reason: str | None
    created_by: UUID
    created_at: datetime
    metadata: dict[str, Any]


class MemoryResponse(MemoryBase):
    model_config = ConfigDict(from_attributes=True)

    memory_id: UUID
    project_id: UUID
    partition_id: UUID
    owner_agent_id: UUID
    status: str
    current_version: int
    created_at: datetime
    updated_at: datetime
    version: MemoryVersionResponse | None = None


class MemoryListResponse(BaseModel):
    data: list[MemoryResponse]
    meta: dict[str, Any]


class MemoryHistoryResponse(BaseModel):
    data: list[MemoryVersionResponse]
    meta: dict[str, Any]


class SearchRequest(BaseModel):
    project_id: str
    query: str
    partitions: list[str] | None = None
    memory_types: list[str] | None = None
    visibility: list[str] | None = None
    tags: list[str] | None = None
    date_from: str | None = None
    date_to: str | None = None
    limit: int = 20
    offset: int = 0
    rank_by: str = Field(default="relevance", pattern=r"^(relevance|recency|hybrid)$")


class SearchResult(BaseModel):
    memory_id: UUID
    title: str | None
    snippet: str
    memory_type: str
    partition_id: UUID
    owner_agent_id: UUID
    version: int
    score: float
    created_at: datetime
    updated_at: datetime


class SearchResponse(BaseModel):
    data: list[SearchResult]
    meta: dict[str, Any]


class MemoryRepository:
    """Memory repository with versioning and FTS5 support."""

    def __init__(self, project_db: ProjectDatabase) -> None:
        self.db = project_db

    async def create(
        self,
        memory_id: str,
        project_id: str,
        partition_id: str,
        owner_agent_id: str,
        memory_type: str,
        visibility: str,
        title: str | None,
        content: str,
        tags: list[str],
        metadata: dict[str, Any],
        source_type: str = "agent_generation",
        source_agent_id: str | None = None,
        source_reference: str | None = None,
    ) -> dict[str, Any]:
        now = utc_now()
        content_hash = hashlib.sha256(content.encode()).hexdigest()
        version_id = str(uuid.uuid4())

        pool = await self.db._get_pool()
        async with pool.acquire() as conn:
            await conn.execute("BEGIN IMMEDIATE TRANSACTION")
            try:
                await conn.execute(
                    """
                    INSERT INTO memories (memory_id, project_id, partition_id,
                                          owner_agent_id, memory_type, visibility, status,
                                          current_version, title, tags, metadata, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        memory_id,
                        project_id,
                        partition_id,
                        owner_agent_id,
                        memory_type,
                        visibility,
                        "active",
                        1,
                        title,
                        json.dumps(tags),
                        json.dumps(metadata),
                        now,
                        now,
                    ),
                )

                await conn.execute(
                    """
                    INSERT INTO memory_versions (version_id, memory_id, version_number,
                                                 content, content_hash, change_reason,
                                                 created_by, created_at, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        version_id,
                        memory_id,
                        1,
                        content,
                        content_hash,
                        "Initial creation",
                        owner_agent_id,
                        now,
                        "{}",
                    ),
                )

                await conn.execute(
                    """
                    INSERT INTO memory_sources (source_id, memory_id, source_type,
                                                source_agent_id, source_reference,
                                                source_metadata, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(uuid.uuid4()),
                        memory_id,
                        source_type,
                        source_agent_id,
                        source_reference,
                        "{}",
                        now,
                    ),
                )

                await conn.commit()
            except Exception:
                await conn.rollback()
                raise

        return {
            "memory_id": memory_id,
            "project_id": project_id,
            "partition_id": partition_id,
            "owner_agent_id": owner_agent_id,
            "memory_type": memory_type,
            "visibility": visibility,
            "status": "active",
            "current_version": 1,
            "title": title,
            "tags": tags,
            "metadata": metadata,
            "created_at": now,
            "updated_at": now,
            "version": {
                "version_id": version_id,
                "memory_id": memory_id,
                "version_number": 1,
                "content": content,
                "content_hash": content_hash,
                "change_reason": "Initial creation",
                "created_by": owner_agent_id,
                "created_at": now,
                "metadata": {},
            },
        }

    async def get_by_id(self, memory_id: str, version: str = "latest") -> dict[str, Any] | None:
        row = await self.db.fetchone(
            "SELECT memory_id, project_id, partition_id, owner_agent_id, memory_type, "
            "visibility, status, current_version, title, tags, metadata, created_at, updated_at "
            "FROM memories WHERE memory_id = ?",
            (memory_id,),
        )
        if not row:
            return None

        memory = dict(row)
        memory["tags"] = json.loads(memory["tags"])
        memory["metadata"] = json.loads(memory["metadata"])

        if version == "latest":
            version_num = memory["current_version"]
        else:
            try:
                version_num = int(version)
            except ValueError:
                version_num = memory["current_version"]

        version_row = await self.db.fetchone(
            "SELECT version_id, memory_id, version_number, content, content_hash, "
            "change_reason, created_by, created_at, metadata "
            "FROM memory_versions WHERE memory_id = ? AND version_number = ?",
            (memory_id, version_num),
        )
        if version_row:
            version_data = dict(version_row)
            version_data["metadata"] = json.loads(version_data["metadata"])
            memory["version"] = version_data

        return memory

    async def update(
        self,
        memory_id: str,
        owner_agent_id: str,
        content: str | None = None,
        title: str | None = None,
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
        change_reason: str | None = None,
        expected_version: int = 1,
    ) -> dict[str, Any] | None:
        memory = await self.get_by_id(memory_id)
        if not memory:
            return None

        if memory["current_version"] != expected_version:
            raise VersionConflictError(expected_version, memory["current_version"])

        new_version = memory["current_version"] + 1
        now = utc_now()

        update_fields = []
        update_params = []

        if content is not None:
            content_hash = hashlib.sha256(content.encode()).hexdigest()
            version_id = str(uuid.uuid4())

            await self.db.execute(
                """
                INSERT INTO memory_versions (version_id, memory_id, version_number,
                                             content, content_hash, change_reason,
                                             created_by, created_at, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    version_id,
                    memory_id,
                    new_version,
                    content,
                    content_hash,
                    change_reason or "Updated",
                    owner_agent_id,
                    now,
                    "{}",
                ),
            )
            update_fields.append("current_version = ?")
            update_params.append(new_version)

        if title is not None:
            update_fields.append("title = ?")
            update_params.append(title)

        if tags is not None:
            update_fields.append("tags = ?")
            update_params.append(json.dumps(tags))

        if metadata is not None:
            update_fields.append("metadata = ?")
            update_params.append(json.dumps(metadata))

        update_fields.append("updated_at = ?")
        update_params.append(now)
        update_params.append(memory_id)

        await self.db.execute(
            f"UPDATE memories SET {', '.join(update_fields)} WHERE memory_id = ?",
            tuple(update_params),
        )

        return await self.get_by_id(memory_id)

    async def archive(self, memory_id: str) -> bool:
        cursor = await self.db.execute(
            "UPDATE memories SET status = 'archived', updated_at = datetime('now') WHERE memory_id = ?",
            (memory_id,),
        )
        return (cursor.rowcount or 0) > 0

    async def delete(self, memory_id: str) -> bool:
        cursor = await self.db.execute(
            "DELETE FROM memories WHERE memory_id = ?",
            (memory_id,),
        )
        return (cursor.rowcount or 0) > 0

    async def list(
        self,
        project_id: str,
        partition_id: str | None = None,
        memory_type: str | None = None,
        visibility: str | None = None,
        status: str = "active",
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        query = (
            "SELECT memory_id, project_id, partition_id, owner_agent_id, memory_type, "
            "visibility, status, current_version, title, tags, metadata, created_at, updated_at "
            "FROM memories WHERE project_id = ? AND status = ?"
        )
        params: list[str | int] = [project_id, status]

        if partition_id:
            query += " AND partition_id = ?"
            params.append(partition_id)

        if memory_type:
            query += " AND memory_type = ?"
            params.append(memory_type)

        if visibility:
            query += " AND visibility = ?"
            params.append(visibility)

        query += " ORDER BY updated_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        rows = await self.db.fetchall(query, tuple(params))
        results = []
        for row in rows:
            memory = dict(row)
            memory["tags"] = json.loads(memory["tags"])
            memory["metadata"] = json.loads(memory["metadata"])
            results.append(memory)
        return results

    async def count(
        self,
        project_id: str,
        partition_id: str | None = None,
        memory_type: str | None = None,
        visibility: str | None = None,
        status: str = "active",
    ) -> int:
        query = "SELECT COUNT(*) FROM memories WHERE project_id = ? AND status = ?"
        params = [project_id, status]

        if partition_id:
            query += " AND partition_id = ?"
            params.append(partition_id)

        if memory_type:
            query += " AND memory_type = ?"
            params.append(memory_type)

        if visibility:
            query += " AND visibility = ?"
            params.append(visibility)

        row = await self.db.fetchone(query, tuple(params))
        return row[0] if row else 0

    async def get_history(self, memory_id: str, limit: int = 20, offset: int = 0) -> list[dict[str, Any]]:  # type: ignore[valid-type]
        rows = await self.db.fetchall(
            "SELECT version_id, memory_id, version_number, content, content_hash, "
            "change_reason, created_by, created_at, metadata "
            "FROM memory_versions WHERE memory_id = ? ORDER BY version_number DESC LIMIT ? OFFSET ?",
            (memory_id, limit, offset),
        )
        results = []
        for row in rows:
            version = dict(row)
            version["metadata"] = json.loads(version["metadata"])
            results.append(version)
        return results

    async def search(self, request: SearchRequest) -> SearchResponse:
        conditions = ["m.project_id = ?", "m.status = 'active'"]
        params: list[Any] = [request.project_id]

        if request.partitions:
            placeholders = ",".join(["?"] * len(request.partitions))
            conditions.append(f"m.partition_id IN ({placeholders})")
            params.extend(request.partitions)

        if request.memory_types:
            placeholders = ",".join(["?"] * len(request.memory_types))
            conditions.append(f"m.memory_type IN ({placeholders})")
            params.extend(request.memory_types)

        if request.visibility:
            placeholders = ",".join(["?"] * len(request.visibility))
            conditions.append(f"m.visibility IN ({placeholders})")
            params.extend(request.visibility)

        if request.tags:
            for tag in request.tags:
                conditions.append("m.tags LIKE ?")
                params.append(f'%"{tag}"%')

        if request.date_from:
            conditions.append("m.created_at >= ?")
            params.append(request.date_from)

        if request.date_to:
            conditions.append("m.created_at <= ?")
            params.append(request.date_to)

        where_clause = " AND ".join(conditions)

        if request.rank_by in {"relevance", "hybrid"}:
            query = f"""
            SELECT m.memory_id, m.title, mv.content, m.memory_type, m.partition_id,
                   m.owner_agent_id, m.current_version, m.created_at, m.updated_at,
                   rank
            FROM memory_fts f
            JOIN memories m ON f.memory_id = m.memory_id
            JOIN memory_versions mv ON mv.memory_id = m.memory_id
                 AND mv.version_number = m.current_version
            WHERE {where_clause} AND f.content_text MATCH ?
            ORDER BY rank
            LIMIT ? OFFSET ?
            """
            params.append(request.query)
            params.extend([request.limit, request.offset])
        else:
            query = f"""
            SELECT m.memory_id, m.title, mv.content, m.memory_type, m.partition_id,
                   m.owner_agent_id, m.current_version, m.created_at, m.updated_at
            FROM memories m
            JOIN memory_versions mv ON mv.memory_id = m.memory_id
                 AND mv.version_number = m.current_version
            WHERE {where_clause}
            ORDER BY m.updated_at DESC
            LIMIT ? OFFSET ?
            """
            params.extend([request.limit, request.offset])

        rows = await self.db.fetchall(query, tuple(params))

        results = []
        for row in rows:
            content = row[2] if len(row) > 2 else ""
            snippet = content[:SNIPPET_MAX_LENGTH] + "..." if len(content) > SNIPPET_MAX_LENGTH else content
            results.append(
                SearchResult(
                    memory_id=UUID(row[0]),
                    title=row[1],
                    snippet=snippet,
                    memory_type=row[3],
                    partition_id=UUID(row[4]),
                    owner_agent_id=UUID(row[5]),
                    version=row[6],
                    score=1.0,
                    created_at=datetime.fromisoformat(row[7]),
                    updated_at=datetime.fromisoformat(row[8]),
                )
            )

        return SearchResponse(
            data=results,
            meta={"total": len(results), "limit": request.limit, "offset": request.offset},
        )


class MemoryService:
    """Memory service with versioning and search."""

    def __init__(self, project_db: ProjectDatabase) -> None:
        self.repo = MemoryRepository(project_db)

    async def create(
        self,
        project_id: str,
        partition_id: str,
        owner_agent_id: str,
        memory_type: str,
        visibility: str,
        title: str | None,
        content: str,
        tags: list[str],
        metadata: dict[str, Any],
        source_type: str = "agent_generation",
        source_agent_id: str | None = None,
        source_reference: str | None = None,
    ) -> MemoryResponse:
        memory_id = str(uuid.uuid4())
        data = await self.repo.create(
            memory_id=memory_id,
            project_id=project_id,
            partition_id=partition_id,
            owner_agent_id=owner_agent_id,
            memory_type=memory_type,
            visibility=visibility,
            title=title,
            content=content,
            tags=tags,
            metadata=metadata,
            source_type=source_type,
            source_agent_id=source_agent_id,
            source_reference=source_reference,
        )
        return MemoryResponse(**data)

    async def get(self, memory_id: str, version: str = "latest") -> MemoryResponse | None:
        data = await self.repo.get_by_id(memory_id, version)
        return MemoryResponse(**data) if data else None

    async def update(
        self,
        memory_id: str,
        owner_agent_id: str,
        content: str | None = None,
        title: str | None = None,
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
        change_reason: str | None = None,
        expected_version: int = 1,
    ) -> MemoryResponse | None:
        data = await self.repo.update(
            memory_id=memory_id,
            owner_agent_id=owner_agent_id,
            content=content,
            title=title,
            tags=tags,
            metadata=metadata,
            change_reason=change_reason,
            expected_version=expected_version,
        )
        return MemoryResponse(**data) if data else None

    async def archive(self, memory_id: str) -> bool:
        return await self.repo.archive(memory_id)

    async def delete(self, memory_id: str) -> bool:
        return await self.repo.delete(memory_id)

    async def list(
        self,
        project_id: str,
        partition_id: str | None = None,
        memory_type: str | None = None,
        visibility: str | None = None,
        status: str = "active",
        limit: int = 50,
        offset: int = 0,
    ) -> MemoryListResponse:
        memories_data = await self.repo.list(
            project_id, partition_id, memory_type, visibility, status, limit, offset
        )
        total = await self.repo.count(project_id, partition_id, memory_type, visibility, status)
        memories = [MemoryResponse(**m) for m in memories_data]
        return MemoryListResponse(data=memories, meta={"total": total, "limit": limit, "offset": offset})

    async def get_history(self, memory_id: str, limit: int = 20, offset: int = 0) -> MemoryHistoryResponse:
        versions_data: list[dict[str, Any]] = await self.repo.get_history(memory_id, limit, offset)
        versions = [MemoryVersionResponse(**v) for v in versions_data]
        return MemoryHistoryResponse(data=versions, meta={"total": len(versions), "limit": limit, "offset": offset})

    async def restore_version(
        self,
        memory_id: str,
        owner_agent_id: str,
        version_number: int,
        change_reason: str | None = None,
    ) -> MemoryResponse | None:
        memory = await self.repo.get_by_id(memory_id)
        if not memory:
            return None

        version_row = await self.repo.db.fetchone(
            "SELECT content FROM memory_versions WHERE memory_id = ? AND version_number = ?",
            (memory_id, version_number),
        )
        if not version_row:
            return None

        content = version_row[0]
        return await self.update(
            memory_id=memory_id,
            owner_agent_id=owner_agent_id,
            content=content,
            change_reason=change_reason or f"Restored from version {version_number}",
            expected_version=memory["current_version"],
        )

    async def publish(
        self,
        memory_id: str,
        owner_agent_id: str,
        target_partition_id: str,
        change_reason: str | None = None,
    ) -> MemoryResponse | None:
        memory = await self.repo.get_by_id(memory_id)
        if not memory:
            return None

        if memory["owner_agent_id"] != owner_agent_id:
            raise AuthorizationError("Only the owner can publish a memory")

        if memory["visibility"] == "project_shared":
            return await self.get(memory_id)

        new_memory_id = str(uuid.uuid4())
        now = utc_now()
        content_hash = hashlib.sha256(memory["version"]["content"].encode()).hexdigest()
        version_id = str(uuid.uuid4())

        pool = await self.repo.db._get_pool()
        async with pool.acquire() as conn:
            await conn.execute("BEGIN IMMEDIATE TRANSACTION")
            try:
                await conn.execute(
                    """
                    INSERT INTO memories (memory_id, project_id, partition_id, owner_agent_id,
                                          memory_type, visibility, status, current_version, title,
                                          tags, metadata, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        new_memory_id,
                        memory["project_id"],
                        target_partition_id,
                        owner_agent_id,
                        memory["memory_type"],
                        "project_shared",
                        "active",
                        1,
                        memory["title"],
                        json.dumps(memory["tags"]),
                        json.dumps({**memory["metadata"], "published_from": memory_id}),
                        now,
                        now,
                    ),
                )

                await conn.execute(
                    """
                    INSERT INTO memory_versions (version_id, memory_id, version_number,
                                                 content, content_hash, change_reason,
                                                 created_by, created_at, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        version_id,
                        new_memory_id,
                        1,
                        memory["version"]["content"],
                        content_hash,
                        change_reason or f"Published from {memory_id}",
                        owner_agent_id,
                        now,
                        "{}",
                    ),
                )

                await conn.execute(
                    """
                    INSERT INTO memory_sources (source_id, memory_id, source_type,
                                                source_agent_id, source_reference,
                                                source_metadata, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(uuid.uuid4()),
                        new_memory_id,
                        "publication",
                        owner_agent_id,
                        memory_id,
                        "{}",
                        now,
                    ),
                )

                await conn.commit()
            except Exception:
                await conn.rollback()
                raise

        return await self.get(new_memory_id)

    async def search(self, request: SearchRequest) -> SearchResponse:
        return await self.repo.search(request)
