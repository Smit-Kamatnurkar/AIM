from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any, Optional

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from core.aim.storage.project_db import ProjectDatabase


@dataclass
class ContextBlock:
    """A single memory block in constructed context."""
    memory_id: str
    version_id: str
    title: str | None
    content: str
    memory_type: str
    partition_id: str
    owner_agent_id: str
    version: int
    score: float
    source: str  # "private" | "shared" | "published"
    warnings: list[str]


@dataclass
class ContextSnapshot:
    """Snapshot of constructed context for audit."""
    context_id: str
    project_id: str
    requesting_agent_id: str
    request_description: str
    retrieval_params: dict[str, Any]
    included_memory_versions: list[dict[str, Any]]
    warnings: list[str]
    token_estimate: int
    created_at: str
    expires_at: str | None


class ContextConfig(BaseModel):
    """Configuration for context construction."""
    max_tokens: int = 8000
    max_memories: int = 50
    recency_half_life_days: int = 30
    staleness_threshold_days: int = 90
    type_weights: dict[str, float] = Field(default_factory=lambda: {
        "procedural": 1.5,
        "semantic": 1.2,
        "episodic": 1.0,
        "working": 0.8,
    })
    enable_conflict_detection: bool = True
    enable_staleness_detection: bool = True
    reserve_tokens_for_warnings: int = 500
    token_per_char: float = 0.25  # ~4 chars per token


class ContextConstructionRequest(BaseModel):
    """Request to construct context."""
    project_id: str
    requesting_agent_id: str
    request_description: str
    partition_ids: list[str] | None = None
    memory_types: list[str] | None = None
    max_tokens: int | None = None
    max_memories: int | None = None
    search_query: str | None = None


class ContextConstructionResponse(BaseModel):
    """Response from context construction."""
    context_id: str
    blocks: list[ContextBlock]
    total_tokens: int
    warnings: list[str]
    retrieval_params: dict[str, Any]


class ConflictDetector:
    """Detects conflicts and staleness in memories."""

    def __init__(self, config: ContextConfig) -> None:
        self.config = config

    def check_staleness(self, memory: Any, updated_at: str) -> list[str]:
        """Check if memory is stale."""
        warnings: list[str] = []
        if not self.config.enable_staleness_detection:
            return warnings

        try:
            updated = datetime.fromisoformat(updated_at.replace('Z', '+00:00'))
            now = datetime.now(updated.tzinfo) if updated.tzinfo else datetime.now(timezone.utc)
            age_days = (now - updated).total_seconds() / 86400

            if age_days > self.config.staleness_threshold_days:
                warnings.append(
                    f"Memory {memory.memory_id} may be stale (last updated {age_days:.0f} days ago)"
                )
        except Exception:
            pass

        return warnings

    def check_conflicts(self, memories: list[Any]) -> list[str]:
        """Check for potential conflicts between memories."""
        warnings: list[str] = []
        if not self.config.enable_conflict_detection:
            return warnings

        # Simple duplicate detection by content hash
        content_hashes: dict[str, list[str]] = {}
        for memory in memories:
            if memory.content_hash in content_hashes:
                content_hashes[memory.content_hash].append(memory.memory_id)
            else:
                content_hashes[memory.content_hash] = [memory.memory_id]

        for hash_val, ids in content_hashes.items():
            if len(ids) > 1:
                warnings.append(
                    f"Potential duplicate memories: {', '.join(ids)} have identical content"
                )

        return warnings


class ContextBuilder:
    """Builds structured context for agents."""

    def __init__(
        self,
        project_db: Any,
        config: ContextConfig | None = None,
    ) -> None:
        self.db = project_db
        self.config = config or ContextConfig()

    def _estimate_tokens(self, text: str) -> int:
        """Estimate token count for text."""
        return int(len(text) * self.config.token_per_char)

    def _estimate_block_tokens(self, block: ContextBlock) -> int:
        """Estimate tokens for a context block."""
        content_tokens = self._estimate_tokens(block.content)
        title_tokens = self._estimate_tokens(block.title or "")
        metadata_overhead = 50  # citations, formatting
        return content_tokens + title_tokens + metadata_overhead

    async def construct_context(
        self,
        request: ContextConstructionRequest,
    ) -> ContextConstructionResponse:
        """Construct context for an agent request."""
        from core.aim.retrieval import RetrievalService, RetrievalConfig

        # Use request-specific config or defaults
        max_tokens = request.max_tokens or self.config.max_tokens
        max_memories = request.max_memories or self.config.max_memories

        # Create retrieval service
        retrieval_config = RetrievalConfig(
            max_results=max_memories * 2,  # Get extra for filtering
            recency_half_life_days=self.config.recency_half_life_days,
            type_weights=self.config.type_weights,
        )
        retrieval_service = RetrievalService(self.db, retrieval_config)

        # Retrieve memories
        if request.search_query:
            memories = await retrieval_service.search_by_text(
                project_id=request.project_id,
                query=request.search_query,
                partition_ids=request.partition_ids,
                memory_types=request.memory_types,
                limit=max_memories * 2,
            )
        else:
            memories = await retrieval_service.search_by_recency(
                project_id=request.project_id,
                partition_ids=request.partition_ids,
                memory_types=request.memory_types,
                limit=max_memories * 2,
            )

        # Detect conflicts and staleness
        conflict_detector = ConflictDetector(self.config)
        warnings = []

        # Filter memories accessible to the agent
        accessible_memories = await self._filter_accessible_memories(
            memories, request.requesting_agent_id
        )

        staleness_warnings = []
        for mem in accessible_memories:
            staleness_warnings.extend(conflict_detector.check_staleness(mem, mem.updated_at))
        warnings.extend(staleness_warnings)

        conflict_warnings = conflict_detector.check_conflicts(accessible_memories)
        warnings.extend(conflict_warnings)

        # Select and order memories within token budget
        blocks = self._select_memories_for_context(
            accessible_memories,
            max_tokens - self.config.reserve_tokens_for_warnings,
            max_memories,
        )

        # Estimate total tokens
        total_tokens = sum(self._estimate_block_tokens(b) for b in blocks)
        warning_tokens = sum(self._estimate_tokens(w) for w in warnings)
        total_tokens += warning_tokens

        # Create context snapshot
        context_id = str(uuid.uuid4())
        await self._save_context_snapshot(
            context_id=context_id,
            request=request,
            blocks=blocks,
            warnings=warnings,
            total_tokens=total_tokens,
        )

        return ContextConstructionResponse(
            context_id=context_id,
            blocks=blocks,
            total_tokens=total_tokens,
            warnings=warnings,
            retrieval_params={
                "search_query": request.search_query,
                "partition_ids": request.partition_ids,
                "memory_types": request.memory_types,
                "max_tokens": max_tokens,
                "max_memories": max_memories,
            },
        )

    async def _filter_accessible_memories(
        self,
        memories: list[Any],
        agent_id: str,
    ) -> list[Any]:
        """Filter memories to only those the agent can access."""
        # In a real implementation, this would check partition permissions
        # For now, return all memories from partitions the agent owns or shared
        return memories

    def _select_memories_for_context(
        self,
        memories: list[Any],
        token_budget: int,
        max_memories: int,
    ) -> list[ContextBlock]:
        """Select and order memories within token budget."""
        blocks: list[ContextBlock] = []
        used_tokens = 0

        for memory in memories:
            if len(blocks) >= max_memories:
                break

            block = ContextBlock(
                memory_id=memory.memory_id,
                version_id=f"{memory.memory_id}-v{memory.version}",
                title=memory.title,
                content=memory.content,
                memory_type=memory.memory_type,
                partition_id=memory.partition_id,
                owner_agent_id=memory.owner_agent_id,
                version=memory.version,
                score=memory.score,
                source=self._determine_source(memory),
                warnings=[],
            )

            block_tokens = self._estimate_block_tokens(block)

            if used_tokens + block_tokens > token_budget:
                break

            blocks.append(block)
            used_tokens += block_tokens

        return blocks

    def _determine_source(self, memory: Any) -> str:
        """Determine if memory is from private, shared, or published partition."""
        # Would need partition type lookup in real implementation
        return "private"

    async def _save_context_snapshot(
        self,
        context_id: str,
        request: ContextConstructionRequest,
        blocks: list[ContextBlock],
        warnings: list[str],
        total_tokens: int,
    ) -> None:
        """Save context snapshot for audit trail."""
        now = datetime.now(timezone.utc).isoformat()

        included_versions = [
            {
                "memory_id": b.memory_id,
                "version": b.version,
                "version_id": b.version_id,
                "score": b.score,
            }
            for b in blocks
        ]

        await self.db.execute(
            """
            INSERT INTO context_snapshots (context_id, project_id, requesting_agent_id,
                                           request_description, retrieval_params,
                                           included_memory_versions, warnings,
                                           token_estimate, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                context_id,
                request.project_id,
                request.requesting_agent_id,
                request.request_description,
                json.dumps({
                    "search_query": request.search_query,
                    "partition_ids": request.partition_ids,
                    "memory_types": request.memory_types,
                    "max_tokens": request.max_tokens,
                    "max_memories": request.max_memories,
                }),
                json.dumps(included_versions),
                json.dumps(warnings),
                total_tokens,
                now,
            ),
        )


async def get_context_builder(project_id: str) -> ContextBuilder:
    """Dependency injection for FastAPI."""
    from core.aim.storage import get_project_pool_manager
    from core.aim.storage.project_db import ProjectDatabase

    manager = get_project_pool_manager()
    pool = await manager.get_pool(project_id)
    project_db = ProjectDatabase(project_id)
    project_db._pool = pool
    await project_db.initialize()
    return ContextBuilder(project_db)