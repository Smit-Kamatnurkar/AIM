from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, Any, Optional

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from core.aim.storage.project_db import ProjectDatabase


class VersionStatus(str, Enum):
    """Status of a memory version."""
    CURRENT = "current"
    HISTORICAL = "historical"
    RESTORED = "restored"


class VersionInfo(BaseModel):
    """Information about a memory version."""
    version_number: int
    content_hash: str
    change_reason: str | None
    created_by: str
    created_at: str
    status: VersionStatus = VersionStatus.HISTORICAL
    metadata: dict[str, Any] = Field(default_factory=dict)


class VersionConflict(BaseModel):
    """Details of a version conflict."""
    memory_id: str
    expected_version: int
    actual_version: int
    conflicting_agent: str
    timestamp: str


class VersionService:
    """Service for managing memory versions and handling conflicts."""

    def __init__(self, project_db: ProjectDatabase) -> None:
        self.db = project_db

    async def get_version_info(
        self,
        memory_id: str,
        version_number: int,
    ) -> VersionInfo | None:
        """Get detailed information about a specific version."""
        row = await self.db.fetchone(
            """
            SELECT version_number, content_hash, change_reason, created_by,
                   created_at, metadata
            FROM memory_versions
            WHERE memory_id = ? AND version_number = ?
            """,
            (memory_id, version_number),
        )
        if not row:
            return None

        data = dict(row)
        data["metadata"] = data["metadata"] or "{}"
        if isinstance(data["metadata"], str):
            import json
            data["metadata"] = json.loads(data["metadata"])

        # Check if this is the current version
        current = await self.db.fetchone(
            "SELECT current_version FROM memories WHERE memory_id = ?",
            (memory_id,),
        )
        is_current = current and current[0] == version_number

        return VersionInfo(
            version_number=data["version_number"],
            content_hash=data["content_hash"],
            change_reason=data["change_reason"],
            created_by=data["created_by"],
            created_at=data["created_at"],
            status=VersionStatus.CURRENT if is_current else VersionStatus.HISTORICAL,
            metadata=data["metadata"],
        )

    async def list_versions(
        self,
        memory_id: str,
        limit: int = 50,
        offset: int = 0,
    ) -> list[VersionInfo]:
        """List all versions of a memory."""
        rows = await self.db.fetchall(
            """
            SELECT version_number, content_hash, change_reason, created_by,
                   created_at, metadata
            FROM memory_versions
            WHERE memory_id = ?
            ORDER BY version_number DESC
            LIMIT ? OFFSET ?
            """,
            (memory_id, limit, offset),
        )

        # Get current version
        current = await self.db.fetchone(
            "SELECT current_version FROM memories WHERE memory_id = ?",
            (memory_id,),
        )
        current_version = current[0] if current else 0

        results = []
        for row in rows:
            data = dict(row)
            data["metadata"] = data["metadata"] or "{}"
            if isinstance(data["metadata"], str):
                import json
                data["metadata"] = json.loads(data["metadata"])

            is_current = data["version_number"] == current_version
            results.append(VersionInfo(
                version_number=data["version_number"],
                content_hash=data["content_hash"],
                change_reason=data["change_reason"],
                created_by=data["created_by"],
                created_at=data["created_at"],
                status=VersionStatus.CURRENT if is_current else VersionStatus.HISTORICAL,
                metadata=data["metadata"],
            ))
        return results

    async def compare_versions(
        self,
        memory_id: str,
        version_a: int,
        version_b: int,
    ) -> dict[str, Any]:
        """Compare two versions of a memory."""
        v_a = await self.get_version_info(memory_id, version_a)
        v_b = await self.get_version_info(memory_id, version_b)

        if not v_a or not v_b:
            raise ValueError("One or both versions not found")

        return {
            "version_a": v_a.model_dump(),
            "version_b": v_b.model_dump(),
            "same_content": v_a.content_hash == v_b.content_hash,
        }

    async def get_version_stats(self, memory_id: str) -> dict[str, Any]:
        """Get statistics about a memory's version history."""
        row = await self.db.fetchone(
            "SELECT current_version FROM memories WHERE memory_id = ?",
            (memory_id,),
        )
        if not row:
            return {}

        current_version = row[0]

        count_row = await self.db.fetchone(
            "SELECT COUNT(*) FROM memory_versions WHERE memory_id = ?",
            (memory_id,),
        )
        total_versions = count_row[0] if count_row else 0

        # Get first version date
        first_row = await self.db.fetchone(
            "SELECT created_at FROM memory_versions WHERE memory_id = ? ORDER BY version_number ASC LIMIT 1",
            (memory_id,),
        )
        first_version_date = first_row[0] if first_row else None

        # Get last version date
        last_row = await self.db.fetchone(
            "SELECT created_at FROM memory_versions WHERE memory_id = ? ORDER BY version_number DESC LIMIT 1",
            (memory_id,),
        )
        last_version_date = last_row[0] if last_row else None

        return {
            "memory_id": memory_id,
            "total_versions": total_versions,
            "current_version": current_version,
            "first_version_date": first_version_date,
            "last_version_date": last_version_date,
        }


@dataclass
class OptimisticLockResult:
    """Result of an optimistic lock operation."""
    success: bool
    new_version: int | None = None
    conflict: VersionConflict | None = None


class OptimisticLockManager:
    """Manages optimistic locking for memory updates."""

    def __init__(self, project_db: ProjectDatabase) -> None:
        self.db = project_db

    async def acquire_lock(
        self,
        memory_id: str,
        expected_version: int,
        agent_id: str,
    ) -> OptimisticLockResult:
        """Attempt to acquire a lock for updating a memory."""
        from core.aim.utils import utc_now
        import uuid

        # Check current version
        current = await self.db.fetchone(
            "SELECT current_version FROM memories WHERE memory_id = ?",
            (memory_id,),
        )

        if not current:
            return OptimisticLockResult(
                success=False,
                conflict=VersionConflict(
                    memory_id=memory_id,
                    expected_version=expected_version,
                    actual_version=0,
                    conflicting_agent=agent_id,
                    timestamp=utc_now(),
                ),
            )

        actual_version = current[0]

        if actual_version != expected_version:
            return OptimisticLockResult(
                success=False,
                conflict=VersionConflict(
                    memory_id=memory_id,
                    expected_version=expected_version,
                    actual_version=actual_version,
                    conflicting_agent=agent_id,
                    timestamp=utc_now(),
                ),
            )

        # Lock acquired - increment version
        new_version = actual_version + 1
        now = utc_now()

        await self.db.execute(
            "UPDATE memories SET current_version = ?, updated_at = ? WHERE memory_id = ?",
            (new_version, now, memory_id),
        )

        return OptimisticLockResult(success=True, new_version=new_version)

    async def release_lock(self, memory_id: str) -> None:
        """Release a lock (no-op for optimistic locking)."""
        pass


async def get_version_service(project_id: str) -> VersionService:
    """Dependency injection for FastAPI."""
    from core.aim.storage import get_project_pool_manager
    from core.aim.storage.project_db import ProjectDatabase

    manager = get_project_pool_manager()
    pool = await manager.get_pool(project_id)
    project_db = ProjectDatabase(project_id)
    project_db._pool = pool
    await project_db.initialize()
    return VersionService(project_db)


async def get_lock_manager(project_id: str) -> OptimisticLockManager:
    """Dependency injection for FastAPI."""
    from core.aim.storage import get_project_pool_manager
    from core.aim.storage.project_db import ProjectDatabase

    manager = get_project_pool_manager()
    pool = await manager.get_pool(project_id)
    project_db = ProjectDatabase(project_id)
    project_db._pool = pool
    await project_db.initialize()
    return OptimisticLockManager(project_db)