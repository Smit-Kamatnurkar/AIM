from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any, Optional

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from core.aim.storage.project_db import ProjectDatabase


@dataclass
class RankedMemory:
    """A memory with computed relevance score."""
    memory_id: str
    project_id: str
    partition_id: str
    owner_agent_id: str
    memory_type: str
    visibility: str
    title: str | None
    content: str
    tags: list[str]
    metadata: dict[str, Any]
    version: int
    score: float
    created_at: str
    updated_at: str
    content_hash: str
    change_reason: str | None


class RetrievalConfig(BaseModel):
    """Configuration for retrieval behavior."""
    max_results: int = 50
    recency_half_life_days: int = 30
    type_weights: dict[str, float] = Field(default_factory=lambda: {
        "procedural": 1.5,
        "semantic": 1.2,
        "episodic": 1.0,
        "working": 0.8,
    })
    enable_recency_boost: bool = True
    enable_type_weighting: bool = True
    min_score_threshold: float = 0.01


class RetrievalService:
    """Service for retrieving and ranking memories."""

    def __init__(
        self,
        project_db: ProjectDatabase,
        config: RetrievalConfig | None = None,
    ) -> None:
        self.db = project_db
        self.config = config or RetrievalConfig()

    def _compute_recency_score(self, updated_at: str) -> float:
        """Compute recency boost based on exponential decay."""
        try:
            updated = datetime.fromisoformat(updated_at.replace('Z', '+00:00'))
            now = datetime.now(updated.tzinfo) if updated.tzinfo else datetime.now()
            age_days = (now - updated).total_seconds() / 86400
            half_life = self.config.recency_half_life_days
            return 2 ** (-age_days / half_life) if half_life > 0 else 1.0
        except Exception:
            return 1.0

    def _compute_type_weight(self, memory_type: str) -> float:
        """Get weight for memory type."""
        if not self.config.enable_type_weighting:
            return 1.0
        return self.config.type_weights.get(memory_type, 1.0)

    def _compute_combined_score(
        self,
        fts_rank: float,
        memory_type: str,
        updated_at: str,
    ) -> float:
        """Combine FTS rank with type weight and recency."""
        type_weight = self._compute_type_weight(memory_type)
        recency_score = self._compute_recency_score(updated_at) if self.config.enable_recency_boost else 1.0

        # Normalize FTS rank (lower is better in SQLite FTS5)
        normalized_fts = 1.0 / (1.0 + fts_rank)

        return normalized_fts * type_weight * recency_score

    async def search_by_text(
        self,
        project_id: str,
        query: str,
        partition_ids: list[str] | None = None,
        memory_types: list[str] | None = None,
        visibility: list[str] | None = None,
        tags: list[str] | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[RankedMemory]:
        """Search memories using FTS5 full-text search with ranking."""
        conditions = ["m.project_id = ?", "m.status = 'active'"]
        params: list[Any] = [project_id]

        if partition_ids:
            placeholders = ",".join(["?"] * len(partition_ids))
            conditions.append(f"m.partition_id IN ({placeholders})")
            params.extend(partition_ids)

        if memory_types:
            placeholders = ",".join(["?"] * len(memory_types))
            conditions.append(f"m.memory_type IN ({placeholders})")
            params.extend(memory_types)

        if visibility:
            placeholders = ",".join(["?"] * len(visibility))
            conditions.append(f"m.visibility IN ({placeholders})")
            params.extend(visibility)

        if tags:
            for tag in tags:
                conditions.append("m.tags LIKE ?")
                params.append(f'%"{tag}"%')

        if date_from:
            conditions.append("m.created_at >= ?")
            params.append(date_from)

        if date_to:
            conditions.append("m.created_at <= ?")
            params.append(date_to)

        where_clause = " AND ".join(conditions)

        sql_query = f"""
            SELECT m.memory_id, m.project_id, m.partition_id, m.owner_agent_id,
                   m.memory_type, m.visibility, m.title, mv.content, m.tags,
                   m.metadata, m.current_version, m.created_at, m.updated_at,
                   mv.content_hash, mv.change_reason, rank
            FROM memory_fts f
            JOIN memories m ON f.memory_id = m.memory_id
            JOIN memory_versions mv ON mv.memory_id = m.memory_id AND mv.version_number = m.current_version
            WHERE {where_clause} AND f.content_text MATCH ?
            ORDER BY rank
            LIMIT ? OFFSET ?
        """
        params.extend([query, limit, offset])

        rows = await self.db.fetchall(sql_query, tuple(params))

        results = []
        for row in rows:
            data = dict(row)
            data["tags"] = data["tags"] or "[]"
            data["metadata"] = data["metadata"] or "{}"
            if isinstance(data["tags"], str):
                import json
                data["tags"] = json.loads(data["tags"])
            if isinstance(data["metadata"], str):
                import json
                data["metadata"] = json.loads(data["metadata"])

            score = self._compute_combined_score(
                fts_rank=data["rank"],
                memory_type=data["memory_type"],
                updated_at=data["updated_at"],
            )

            results.append(RankedMemory(
                memory_id=data["memory_id"],
                project_id=data["project_id"],
                partition_id=data["partition_id"],
                owner_agent_id=data["owner_agent_id"],
                memory_type=data["memory_type"],
                visibility=data["visibility"],
                title=data["title"],
                content=data["content"],
                tags=data["tags"],
                metadata=data["metadata"],
                version=data["current_version"],
                score=score,
                created_at=data["created_at"],
                updated_at=data["updated_at"],
                content_hash=data["content_hash"],
                change_reason=data["change_reason"],
            ))

        # Sort by combined score (highest first)
        results.sort(key=lambda x: x.score, reverse=True)
        return results

    async def search_by_recency(
        self,
        project_id: str,
        partition_ids: list[str] | None = None,
        memory_types: list[str] | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[RankedMemory]:
        """Retrieve most recent memories without text query."""
        conditions = ["m.project_id = ?", "m.status = 'active'"]
        params: list[Any] = [project_id]

        if partition_ids:
            placeholders = ",".join(["?"] * len(partition_ids))
            conditions.append(f"m.partition_id IN ({placeholders})")
            params.extend(partition_ids)

        if memory_types:
            placeholders = ",".join(["?"] * len(memory_types))
            conditions.append(f"m.memory_type IN ({placeholders})")
            params.extend(memory_types)

        where_clause = " AND ".join(conditions)

        query = f"""
            SELECT m.memory_id, m.project_id, m.partition_id, m.owner_agent_id,
                   m.memory_type, m.visibility, m.title, mv.content, m.tags,
                   m.metadata, m.current_version, m.created_at, m.updated_at,
                   mv.content_hash, mv.change_reason
            FROM memories m
            JOIN memory_versions mv ON mv.memory_id = m.memory_id AND mv.version_number = m.current_version
            WHERE {where_clause}
            ORDER BY m.updated_at DESC
            LIMIT ? OFFSET ?
        """
        params.extend([limit, offset])

        rows = await self.db.fetchall(query, tuple(params))

        results = []
        for row in rows:
            data = dict(row)
            data["tags"] = data["tags"] or "[]"
            data["metadata"] = data["metadata"] or "{}"
            if isinstance(data["tags"], str):
                import json
                data["tags"] = json.loads(data["tags"])
            if isinstance(data["metadata"], str):
                import json
                data["metadata"] = json.loads(data["metadata"])

            score = self._compute_combined_score(
                fts_rank=0.0,  # No FTS rank for recency-only
                memory_type=data["memory_type"],
                updated_at=data["updated_at"],
            )

            results.append(RankedMemory(
                memory_id=data["memory_id"],
                project_id=data["project_id"],
                partition_id=data["partition_id"],
                owner_agent_id=data["owner_agent_id"],
                memory_type=data["memory_type"],
                visibility=data["visibility"],
                title=data["title"],
                content=data["content"],
                tags=data["tags"],
                metadata=data["metadata"],
                version=data["current_version"],
                score=score,
                created_at=data["created_at"],
                updated_at=data["updated_at"],
                content_hash=data["content_hash"],
                change_reason=data["change_reason"],
            ))

        return results

    async def get_memories_by_type(
        self,
        project_id: str,
        memory_type: str,
        partition_ids: list[str] | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[RankedMemory]:
        """Get memories filtered by type, ranked by recency."""
        return await self.search_by_recency(
            project_id=project_id,
            partition_ids=partition_ids,
            memory_types=[memory_type],
            limit=limit,
            offset=offset,
        )


async def get_retrieval_service(project_id: str) -> RetrievalService:
    """Dependency injection for FastAPI."""
    from core.aim.storage import get_project_pool_manager
    from core.aim.storage.project_db import ProjectDatabase

    manager = get_project_pool_manager()
    pool = await manager.get_pool(project_id)
    project_db = ProjectDatabase(project_id)
    project_db._pool = pool
    await project_db.initialize()
    return RetrievalService(project_db)