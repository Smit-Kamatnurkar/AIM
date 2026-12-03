from __future__ import annotations

import json
import uuid
from typing import TYPE_CHECKING, Any

from core.aim.storage.pool import RegistryPool
from core.aim.utils import utc_now

if TYPE_CHECKING:
    from core.aim.projects.models import ProjectCreate, ProjectUpdate


class RegistryDatabase:
    """Registry database operations (projects table only)."""

    CREATE_PROJECTS_TABLE = """
    CREATE TABLE IF NOT EXISTS projects (
        project_id TEXT PRIMARY KEY NOT NULL,
        name TEXT NOT NULL UNIQUE,
        description TEXT,
        status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'archived', 'deleted')),
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now')),
        config TEXT NOT NULL DEFAULT '{}'
    );
    """

    CREATE_INDEXES = """
    CREATE INDEX IF NOT EXISTS idx_projects_status ON projects(status);
    """

    def __init__(self) -> None:
        self._pool = RegistryPool().pool

    async def initialize(self) -> None:
        """Initialize registry database schema."""
        await self._pool.initialize()
        async with self._pool.acquire() as conn:
            await conn.executescript(self.CREATE_PROJECTS_TABLE)
            await conn.executescript(self.CREATE_INDEXES)
            await conn.commit()

    async def create_project(self, project: ProjectCreate) -> dict[str, Any]:
        """Create a new project in the registry."""
        project_id = str(uuid.uuid4())
        now = utc_now()

        async with self._pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO projects (project_id, name, description, status,
                                     created_at, updated_at, config)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    project.name,
                    project.description,
                    "active",
                    now,
                    now,
                    "{}",
                ),
            )
            await conn.commit()

        return {
            "project_id": project_id,
            "name": project.name,
            "description": project.description,
            "status": "active",
            "created_at": now,
            "updated_at": now,
            "config": {},
        }

    async def get_project(self, project_id: str) -> dict[str, Any] | None:
        """Get project by ID."""
        async with self._pool.acquire() as conn:
            cursor = await conn.execute(
                "SELECT project_id, name, description, status, created_at, "
                "updated_at, config FROM projects WHERE project_id = ?",
                (project_id,),
            )
            row = await cursor.fetchone()
            if row:
                return {
                    "project_id": row[0],
                    "name": row[1],
                    "description": row[2],
                    "status": row[3],
                    "created_at": row[4],
                    "updated_at": row[5],
                    "config": json.loads(row[6]) if row[6] else {},
                }
            return None

    async def get_project_by_name(self, name: str) -> dict[str, Any] | None:
        """Get project by name."""
        async with self._pool.acquire() as conn:
            cursor = await conn.execute(
                "SELECT project_id, name, description, status, created_at, "
                "updated_at, config FROM projects WHERE name = ?",
                (name,),
            )
            row = await cursor.fetchone()
            if row:
                return {
                    "project_id": row[0],
                    "name": row[1],
                    "description": row[2],
                    "status": row[3],
                    "created_at": row[4],
                    "updated_at": row[5],
                    "config": json.loads(row[6]) if row[6] else {},
                }
            return None

    async def list_projects(
        self, status: str | None = None, limit: int = 50, offset: int = 0
    ) -> list[dict[str, Any]]:
        """List projects with optional status filter."""
        query = (
            "SELECT project_id, name, description, status, created_at, "
            "updated_at, config FROM projects"
        )
        params: list[str | int] = []

        if status:
            query += " WHERE status = ?"
            params.append(status)

        query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        async with self._pool.acquire() as conn:
            cursor = await conn.execute(query, params)
            rows = await cursor.fetchall()
            return [
                {
                    "project_id": row[0],
                    "name": row[1],
                    "description": row[2],
                    "status": row[3],
                    "created_at": row[4],
                    "updated_at": row[5],
                    "config": json.loads(row[6]) if row[6] else {},
                }
                for row in rows
            ]

    async def count_projects(self, status: str | None = None) -> int:
        """Count projects with optional status filter."""
        query = "SELECT COUNT(*) FROM projects"
        params: list[str] = []

        if status:
            query += " WHERE status = ?"
            params.append(status)

        async with self._pool.acquire() as conn:
            cursor = await conn.execute(query, params)
            row = await cursor.fetchone()
            return row[0] if row else 0

    async def update_project(self, project_id: str, update: ProjectUpdate) -> dict[str, Any] | None:
        """Update project fields."""
        fields = []
        params: list[Any] = []

        if update.name is not None:
            fields.append("name = ?")
            params.append(update.name)
        if update.description is not None:
            fields.append("description = ?")
            params.append(update.description)
        if update.status is not None:
            fields.append("status = ?")
            params.append(update.status)
        if update.config is not None:
            fields.append("config = ?")
            params.append(update.config)

        if not fields:
            return await self.get_project(project_id)

        fields.append("updated_at = datetime('now')")
        params.append(project_id)

        async with self._pool.acquire() as conn:
            await conn.execute(
                f"UPDATE projects SET {', '.join(fields)} WHERE project_id = ?",
                params,
            )
            await conn.commit()

        return await self.get_project(project_id)

    async def archive_project(self, project_id: str) -> bool:
        """Archive a project."""
        async with self._pool.acquire() as conn:
            cursor = await conn.execute(
                "UPDATE projects SET status = 'archived', updated_at = "
                "datetime('now') WHERE project_id = ? AND status = 'active'",
                (project_id,),
            )
            await conn.commit()
            return cursor.rowcount > 0

    async def delete_project(self, project_id: str) -> bool:
        """Mark project as deleted (soft delete)."""
        async with self._pool.acquire() as conn:
            cursor = await conn.execute(
                "UPDATE projects SET status = 'deleted', updated_at = "
                "datetime('now') WHERE project_id = ?",
                (project_id,),
            )
            await conn.commit()
            return cursor.rowcount > 0
