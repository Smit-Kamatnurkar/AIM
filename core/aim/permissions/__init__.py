from __future__ import annotations

import uuid
from enum import Enum
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, Field

from core.aim.utils import utc_now

if TYPE_CHECKING:
    from core.aim.storage.project_db import ProjectDatabase


class Capability(str, Enum):
    """Agent capabilities for authorization."""
    READ = "READ"
    WRITE = "WRITE"
    ARCHIVE = "ARCHIVE"
    PUBLISH = "PUBLISH"
    DELETE = "DELETE"
    ADMINISTER = "ADMINISTER"


DEFAULT_CAPABILITIES = [
    Capability.READ,
    Capability.WRITE,
    Capability.ARCHIVE,
    Capability.PUBLISH,
]


class AccessPolicy(BaseModel):
    """Access policy for an agent on a partition."""
    policy_id: str
    project_id: str
    agent_id: str
    partition_id: str | None
    capabilities: list[Capability]
    granted_by: str
    granted_at: str
    expires_at: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class AccessPolicyCreate(BaseModel):
    """Request to create an access policy."""
    agent_id: str
    partition_id: str | None = None
    capabilities: list[Capability] = Field(default_factory=lambda: DEFAULT_CAPABILITIES.copy())
    expires_at: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class PermissionService:
    """Service for managing access policies and checking permissions."""

    def __init__(self, project_db: ProjectDatabase) -> None:
        self.db = project_db

    async def grant_access(
        self,
        project_id: str,
        actor_id: str,
        agent_id: str,
        partition_id: str | None,
        capabilities: list[Capability],
        expires_at: str | None = None,
    ) -> AccessPolicy:
        """Grant access to an agent for a partition (or project-wide if None)."""
        import uuid
        from core.aim.utils import utc_now

        policy_id = str(uuid.uuid4())
        now = utc_now()

        # Check if policy already exists
        existing = await self.get_policy(project_id, agent_id, partition_id)
        if existing:
            # Update existing policy
            updated = await self.update_policy(
                project_id=project_id,
                agent_id=agent_id,
                partition_id=partition_id,
                capabilities=capabilities,
                expires_at=expires_at,
            )
            if updated:
                return updated
            # Fall through to create new if update failed

        await self.db.execute(
            """
            INSERT INTO access_policies (policy_id, project_id, agent_id, partition_id,
                                         capabilities, granted_by, granted_at, expires_at, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                policy_id,
                project_id,
                agent_id,
                partition_id,
                ",".join(c.value for c in capabilities),
                actor_id,
                now,
                expires_at,
                "{}",
            ),
        )

        return AccessPolicy(
            policy_id=policy_id,
            project_id=project_id,
            agent_id=agent_id,
            partition_id=partition_id,
            capabilities=capabilities,
            granted_by=actor_id,
            granted_at=now,
            expires_at=expires_at,
            metadata={},
        )

    async def get_policy(
        self,
        project_id: str,
        agent_id: str,
        partition_id: str | None,
    ) -> AccessPolicy | None:
        """Get access policy for an agent on a partition."""
        if partition_id is None:
            query = """
                SELECT policy_id, project_id, agent_id, partition_id, capabilities,
                       granted_by, granted_at, expires_at, metadata
                FROM access_policies
                WHERE project_id = ? AND agent_id = ? AND partition_id IS NULL
            """
            params = [project_id, agent_id]
        else:
            query = """
                SELECT policy_id, project_id, agent_id, partition_id, capabilities,
                       granted_by, granted_at, expires_at, metadata
                FROM access_policies
                WHERE project_id = ? AND agent_id = ? AND partition_id = ?
            """
            params = [project_id, agent_id, partition_id]

        row = await self.db.fetchone(query, tuple(params))
        if not row:
            return None

        data = dict(row)
        data["capabilities"] = [Capability(c.strip()) for c in data["capabilities"].split(",")]
        data["metadata"] = data["metadata"] or "{}"
        if isinstance(data["metadata"], str):
            import json
            data["metadata"] = json.loads(data["metadata"])
        return AccessPolicy(**data)

    async def update_policy(
        self,
        project_id: str,
        agent_id: str,
        partition_id: str | None,
        capabilities: list[Capability],
        expires_at: str | None = None,
    ) -> AccessPolicy | None:
        """Update an existing access policy."""
        from core.aim.utils import utc_now

        now = utc_now()
        cap_str = ",".join(c.value for c in capabilities)

        if partition_id is None:
            query = """
                UPDATE access_policies
                SET capabilities = ?, expires_at = ?, granted_at = ?
                WHERE project_id = ? AND agent_id = ? AND partition_id IS NULL
            """
            params = [cap_str, expires_at, now, project_id, agent_id]
        else:
            query = """
                UPDATE access_policies
                SET capabilities = ?, expires_at = ?, granted_at = ?
                WHERE project_id = ? AND agent_id = ? AND partition_id = ?
            """
            params = [cap_str, expires_at, now, project_id, agent_id, partition_id]

        cursor = await self.db.execute(query, tuple(params))
        if cursor.rowcount == 0:
            return None

        return await self.get_policy(project_id, agent_id, partition_id)

    async def revoke_access(
        self,
        project_id: str,
        agent_id: str,
        partition_id: str | None,
    ) -> bool:
        """Revoke access policy for an agent on a partition."""
        if partition_id is None:
            query = "DELETE FROM access_policies WHERE project_id = ? AND agent_id = ? AND partition_id IS NULL"
            params = [project_id, agent_id]
        else:
            query = "DELETE FROM access_policies WHERE project_id = ? AND agent_id = ? AND partition_id = ?"
            params = [project_id, agent_id, partition_id]

        cursor = await self.db.execute(query, tuple(params))
        return cursor.rowcount > 0

    async def list_policies(
        self,
        project_id: str,
        agent_id: str | None = None,
        partition_id: str | None = None,
    ) -> list[AccessPolicy]:
        """List access policies with optional filters."""
        query = """
            SELECT policy_id, project_id, agent_id, partition_id, capabilities,
                   granted_by, granted_at, expires_at, metadata
            FROM access_policies
            WHERE project_id = ?
        """
        params = [project_id]

        if agent_id:
            query += " AND agent_id = ?"
            params.append(agent_id)

        if partition_id:
            query += " AND partition_id = ?"
            params.append(partition_id)

        rows = await self.db.fetchall(query, tuple(params))
        results = []
        for row in rows:
            data = dict(row)
            data["capabilities"] = [Capability(c.strip()) for c in data["capabilities"].split(",")]
            data["metadata"] = data["metadata"] or "{}"
            if isinstance(data["metadata"], str):
                import json
                data["metadata"] = json.loads(data["metadata"])
            results.append(AccessPolicy(**data))
        return results

    async def check_permission(
        self,
        project_id: str,
        agent_id: str,
        partition_id: str | None,
        required_capability: Capability,
    ) -> bool:
        """Check if an agent has a specific capability on a partition."""
        # Check partition-specific policy
        policy = await self.get_policy(project_id, agent_id, partition_id)
        if policy:
            if required_capability in policy.capabilities:
                if policy.expires_at is None or policy.expires_at > utc_now():
                    return True

        # Check project-wide policy (partition_id = None)
        if partition_id is not None:
            project_policy = await self.get_policy(project_id, agent_id, None)
            if project_policy:
                if required_capability in project_policy.capabilities:
                    if project_policy.expires_at is None or project_policy.expires_at > utc_now():
                        return True

        return False


async def get_permission_service(project_id: str) -> PermissionService:
    """Dependency injection for FastAPI."""
    from core.aim.storage import get_project_pool_manager
    from core.aim.storage.project_db import ProjectDatabase

    manager = get_project_pool_manager()
    pool = await manager.get_pool(project_id)
    project_db = ProjectDatabase(project_id)
    project_db._pool = pool
    await project_db.initialize()
    return PermissionService(project_db)