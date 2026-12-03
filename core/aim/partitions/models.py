from __future__ import annotations

import json
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from core.aim.exceptions import ConflictError
from core.aim.utils import utc_now

if TYPE_CHECKING:
    from core.aim.storage.project_db import ProjectDatabase


class PartitionBase(BaseModel):
    name: str | None = Field(None, max_length=255)
    description: str | None = Field(None, max_length=5000)
    config: dict[str, Any] = Field(default_factory=dict)


class PartitionCreate(PartitionBase):
    partition_type: str = Field(..., pattern=r"^(agent_private|project_shared)$")
    owner_agent_id: str | None = None


class PartitionResponse(PartitionBase):
    model_config = ConfigDict(from_attributes=True)

    partition_id: UUID
    project_id: UUID
    owner_agent_id: UUID | None
    partition_type: str
    visibility: str
    created_at: datetime


class PartitionListResponse(BaseModel):
    data: list[PartitionResponse]
    meta: dict[str, Any]


class PartitionRepository:
    """Partition repository for project database operations."""

    def __init__(self, project_db: ProjectDatabase) -> None:
        self.db = project_db

    async def create(
        self,
        partition_id: str,
        project_id: str,
        owner_agent_id: str | None,
        partition_type: str,
        visibility: str,
        name: str | None,
        description: str | None,
        config: dict[str, Any],
    ) -> dict[str, Any]:
        now = utc_now()
        await self.db.execute(
            """
            INSERT INTO partitions (partition_id, project_id, owner_agent_id,
                                    partition_type, visibility, name, description,
                                    created_at, config)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                partition_id,
                project_id,
                owner_agent_id,
                partition_type,
                visibility,
                name,
                description,
                now,
                str(config),
            ),
        )
        return {
            "partition_id": partition_id,
            "project_id": project_id,
            "owner_agent_id": owner_agent_id,
            "partition_type": partition_type,
            "visibility": visibility,
            "name": name,
            "description": description,
            "created_at": now,
            "config": config,
        }

    async def get_by_id(self, partition_id: str) -> dict[str, Any] | None:
        row = await self.db.fetchone(
            "SELECT partition_id, project_id, owner_agent_id, partition_type, "
            "visibility, name, description, created_at, config "
            "FROM partitions WHERE partition_id = ?",
            (partition_id,),
        )
        if row:
            data = dict(row)
            data["config"] = json.loads(data["config"]) if data["config"] else {}
            return data
        return None

    async def get_private_partition(self, project_id: str, agent_id: str) -> dict[str, Any] | None:
        row = await self.db.fetchone(
            "SELECT partition_id, project_id, owner_agent_id, partition_type, "
            "visibility, name, description, created_at, config "
            "FROM partitions WHERE project_id = ? AND owner_agent_id = ? "
            "AND partition_type = 'agent_private'",
            (project_id, agent_id),
        )
        if row:
            data = dict(row)
            data["config"] = json.loads(data["config"]) if data["config"] else {}
            return data
        return None

    async def get_shared_partition(self, project_id: str) -> dict[str, Any] | None:
        row = await self.db.fetchone(
            "SELECT partition_id, project_id, owner_agent_id, partition_type, "
            "visibility, name, description, created_at, config "
            "FROM partitions WHERE project_id = ? AND partition_type = 'project_shared'",
            (project_id,),
        )
        if row:
            data = dict(row)
            data["config"] = json.loads(data["config"]) if data["config"] else {}
            return data
        return None

    async def list(
        self, project_id: str, partition_type: str | None = None, limit: int = 50, offset: int = 0
    ) -> list[dict[str, Any]]:
        query = (
            "SELECT partition_id, project_id, owner_agent_id, partition_type, "
            "visibility, name, description, created_at, config "
            "FROM partitions WHERE project_id = ?"
        )
        params: list[str | int] = [project_id]

        if partition_type:
            query += " AND partition_type = ?"
            params.append(partition_type)

        query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        rows = await self.db.fetchall(query, tuple(params))
        result = []
        for row in rows:
            data = dict(row)
            data["config"] = json.loads(data["config"]) if data["config"] else {}
            result.append(data)
        return result

    async def count(self, project_id: str, partition_type: str | None = None) -> int:
        query = "SELECT COUNT(*) FROM partitions WHERE project_id = ?"
        params = [project_id]

        if partition_type:
            query += " AND partition_type = ?"
            params.append(partition_type)

        row = await self.db.fetchone(query, tuple(params))
        return row[0] if row else 0


class PartitionService:
    """Partition service with auto-creation logic."""

    def __init__(self, project_db: ProjectDatabase) -> None:
        self.repo = PartitionRepository(project_db)

    async def create_private_partition(
        self, project_id: str, agent_id: str, name: str | None = None
    ) -> PartitionResponse:
        existing = await self.repo.get_private_partition(project_id, agent_id)
        if existing:
            raise ConflictError(f"Private partition for agent {agent_id} already exists")

        partition_id = str(uuid.uuid4())
        data = await self.repo.create(
            partition_id=partition_id,
            project_id=project_id,
            owner_agent_id=agent_id,
            partition_type="agent_private",
            visibility="agent_private",
            name=name or f"Private partition for {agent_id}",
            description=None,
            config={},
        )
        return PartitionResponse(**data)

    async def create_shared_partition(
        self, project_id: str, name: str | None = None
    ) -> PartitionResponse:
        existing = await self.repo.get_shared_partition(project_id)
        if existing:
            raise ConflictError(f"Shared partition for project {project_id} already exists")

        partition_id = str(uuid.uuid4())
        data = await self.repo.create(
            partition_id=partition_id,
            project_id=project_id,
            owner_agent_id=None,
            partition_type="project_shared",
            visibility="project_shared",
            name=name or "Shared partition",
            description=None,
            config={},
        )
        return PartitionResponse(**data)

    async def get(self, partition_id: str) -> PartitionResponse | None:
        data = await self.repo.get_by_id(partition_id)
        return PartitionResponse(**data) if data else None

    async def get_private(self, project_id: str, agent_id: str) -> PartitionResponse | None:
        data = await self.repo.get_private_partition(project_id, agent_id)
        return PartitionResponse(**data) if data else None

    async def get_shared(self, project_id: str) -> PartitionResponse | None:
        data = await self.repo.get_shared_partition(project_id)
        return PartitionResponse(**data) if data else None

    async def list(
        self, project_id: str, partition_type: str | None = None, limit: int = 50, offset: int = 0
    ) -> PartitionListResponse:
        partitions_data = await self.repo.list(project_id, partition_type, limit, offset)
        total = await self.repo.count(project_id, partition_type)
        partitions = [PartitionResponse(**p) for p in partitions_data]
        meta = {"total": total, "limit": limit, "offset": offset}
        return PartitionListResponse(data=partitions, meta=meta)

    async def ensure_default_partitions(
        self, project_id: str, agent_id: str
    ) -> tuple[PartitionResponse, PartitionResponse]:
        """Ensure both private and shared partitions exist for a project/agent."""
        private = await self.get_private(project_id, agent_id)
        if not private:
            private = await self.create_private_partition(project_id, agent_id)

        shared = await self.get_shared(project_id)
        if not shared:
            shared = await self.create_shared_partition(project_id)

        return private, shared
