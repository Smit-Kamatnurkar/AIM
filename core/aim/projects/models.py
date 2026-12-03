from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from core.aim.exceptions import ConflictError

if TYPE_CHECKING:
    from core.aim.storage.registry import RegistryDatabase


class ProjectBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, pattern=r"^[a-zA-Z0-9_-]+$")
    description: str | None = Field(None, max_length=5000)
    config: dict[str, Any] = Field(default_factory=dict)


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255, pattern=r"^[a-zA-Z0-9_-]+$")
    description: str | None = Field(None, max_length=5000)
    status: str | None = Field(None, pattern=r"^(active|archived|deleted)$")
    config: dict[str, Any] | None = None


class ProjectResponse(ProjectBase):
    model_config = ConfigDict(from_attributes=True)

    project_id: UUID
    status: str
    created_at: datetime
    updated_at: datetime


class ProjectListResponse(BaseModel):
    data: list[ProjectResponse]
    meta: dict[str, Any]


class ProjectService:
    """Project service using registry database directly."""

    def __init__(self, registry_db: RegistryDatabase) -> None:
        self.registry_db = registry_db

    async def create(self, project: ProjectCreate) -> ProjectResponse:
        existing = await self.registry_db.get_project_by_name(project.name)
        if existing:
            raise ConflictError(f"Project with name '{project.name}' already exists")

        data = await self.registry_db.create_project(project)
        return ProjectResponse(**data)

    async def get(self, project_id: str) -> ProjectResponse | None:
        data = await self.registry_db.get_project(project_id)
        return ProjectResponse(**data) if data else None

    async def get_by_name(self, name: str) -> ProjectResponse | None:
        data = await self.registry_db.get_project_by_name(name)
        return ProjectResponse(**data) if data else None

    async def list(
        self, status: str | None = None, limit: int = 50, offset: int = 0
    ) -> ProjectListResponse:
        projects_data = await self.registry_db.list_projects(status, limit, offset)
        total = await self.registry_db.count_projects(status)
        projects = [ProjectResponse(**p) for p in projects_data]
        return ProjectListResponse(
            data=projects,
            meta={"total": total, "limit": limit, "offset": offset},
        )

    async def update(self, project_id: str, update: ProjectUpdate) -> ProjectResponse | None:
        data = await self.registry_db.update_project(project_id, update)
        return ProjectResponse(**data) if data else None

    async def archive(self, project_id: str) -> bool:
        return await self.registry_db.archive_project(project_id)

    async def delete(self, project_id: str) -> bool:
        return await self.registry_db.delete_project(project_id)
