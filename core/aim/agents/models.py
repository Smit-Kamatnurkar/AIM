from __future__ import annotations

import json
import secrets
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID

from argon2 import PasswordHasher
from pydantic import BaseModel, ConfigDict, Field

from core.aim.exceptions import ConflictError
from core.aim.partitions.models import PartitionService
from core.aim.storage.config import get_settings
from core.aim.utils import CREDENTIAL_PARTS_COUNT, CREDENTIAL_PREFIX_LENGTH, utc_now

if TYPE_CHECKING:
    from core.aim.storage.project_db import ProjectDatabase


class AgentBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, pattern=r"^[a-zA-Z0-9_-]+$")
    description: str | None = Field(None, max_length=5000)
    role: str | None = Field(None, max_length=100)
    credential_type: str = Field(default="api_key", pattern=r"^(api_key|jwt|mtls)$")


class AgentCreate(AgentBase):
    pass


class AgentUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255, pattern=r"^[a-zA-Z0-9_-]+$")
    description: str | None = Field(None, max_length=5000)
    role: str | None = Field(None, max_length=100)
    status: str | None = Field(None, pattern=r"^(active|suspended|revoked)$")
    metadata: dict[str, Any] | None = None


class AgentCredentialResponse(BaseModel):
    agent_id: UUID
    project_id: UUID
    name: str
    description: str | None
    role: str | None
    credential: str
    credential_type: str
    status: str
    created_at: datetime


class AgentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    agent_id: UUID
    project_id: UUID
    name: str
    description: str | None
    role: str | None
    credential_type: str
    status: str
    created_at: datetime
    last_active_at: datetime | None
    metadata: dict[str, Any]


class AgentListResponse(BaseModel):
    data: list[AgentResponse]
    meta: dict[str, Any]


class CredentialManager:
    """Manages agent credentials using Argon2id hashing."""

    def __init__(self) -> None:
        settings = get_settings()
        self.hasher = PasswordHasher(
            memory_cost=settings.security.argon2_memory_cost_kib,
            time_cost=settings.security.argon2_time_cost,
            parallelism=settings.security.argon2_parallelism,
        )
        self.prefix = settings.security.api_key_prefix
        self.entropy_bits = settings.security.api_key_entropy_bits

    def generate_credential(self, project_id: str, agent_name: str) -> tuple[str, str]:
        """Generate a new credential and its hash."""
        entropy_bytes = self.entropy_bits // 8
        random_part = secrets.token_urlsafe(entropy_bytes)[:43]
        credential = f"{self.prefix}{project_id[:8]}_{agent_name[:8]}_{random_part}"
        credential_hash = self.hasher.hash(credential)
        return credential, credential_hash

    def verify_credential(self, credential: str, credential_hash: str) -> bool:
        """Verify a credential against its hash."""
        try:
            return self.hasher.verify(credential_hash, credential)
        except Exception:
            return False

    def extract_credential_parts(self, credential: str) -> tuple[str, str] | None:
        """Extract project_id prefix and agent_name prefix from credential."""
        if not credential.startswith(self.prefix):
            return None
        # Format: aim_{project_id[:8]}_{agent_name[:8]}_{random}
        parts = credential[len(self.prefix):].split("_", 2)
        if len(parts) != CREDENTIAL_PARTS_COUNT:
            return None
        return parts[0], parts[1]


class AgentRepository:
    """Agent repository for project database operations."""

    def __init__(self, project_db: ProjectDatabase) -> None:
        self.db = project_db

    async def create(
        self,
        agent_id: str,
        project_id: str,
        name: str,
        description: str | None,
        role: str | None,
        credential_hash: str,
        credential_type: str,
        metadata: dict[str, Any],
    ) -> dict[str, Any]:
        now = utc_now()
        await self.db.execute(
            """
            INSERT INTO agents (agent_id, project_id, name, description, role,
                                credential_hash, credential_type, status, created_at, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                agent_id,
                project_id,
                name,
                description,
                role,
                credential_hash,
                credential_type,
                "active",
                now,
                str(metadata),
            ),
        )
        return {
            "agent_id": agent_id,
            "project_id": project_id,
            "name": name,
            "description": description,
            "role": role,
            "credential_type": credential_type,
            "status": "active",
            "created_at": now,
            "last_active_at": None,
            "metadata": metadata,
        }

    async def get_by_id(self, agent_id: str) -> dict[str, Any] | None:
        row = await self.db.fetchone(
            "SELECT agent_id, project_id, name, description, role, credential_hash, "
            "credential_type, status, created_at, last_active_at, metadata "
            "FROM agents WHERE agent_id = ?",
            (agent_id,),
        )
        if row:
            data = dict(row)
            data["metadata"] = json.loads(data["metadata"]) if data["metadata"] else {}
            return data
        return None

    async def get_by_name(self, project_id: str, name: str) -> dict[str, Any] | None:
        row = await self.db.fetchone(
            "SELECT agent_id, project_id, name, description, role, credential_hash, "
            "credential_type, status, created_at, last_active_at, metadata "
            "FROM agents WHERE project_id = ? AND name = ?",
            (project_id, name),
        )
        if row:
            data = dict(row)
            data["metadata"] = json.loads(data["metadata"]) if data["metadata"] else {}
            return data
        return None

    async def list(self, project_id: str, status: str | None = None, limit: int = 50, offset: int = 0) -> list[dict[str, Any]]:
        query = (
            "SELECT agent_id, project_id, name, description, role, credential_hash, "
            "credential_type, status, created_at, last_active_at, metadata "
            "FROM agents WHERE project_id = ?"
        )
        params: list[str | int] = [project_id]

        if status:
            query += " AND status = ?"
            params.append(status)

        query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        rows = await self.db.fetchall(query, tuple(params))
        results = []
        for row in rows:
            data = dict(row)
            data["metadata"] = json.loads(data["metadata"]) if data["metadata"] else {}
            results.append(data)
        return results

    async def count(self, project_id: str, status: str | None = None) -> int:
        query = "SELECT COUNT(*) FROM agents WHERE project_id = ?"
        params = [project_id]

        if status:
            query += " AND status = ?"
            params.append(status)

        row = await self.db.fetchone(query, tuple(params))
        return row[0] if row else 0

    async def update(self, agent_id: str, update: AgentUpdate) -> dict[str, Any] | None:
        fields = []
        params: list[Any] = []

        if update.name is not None:
            fields.append("name = ?")
            params.append(update.name)
        if update.description is not None:
            fields.append("description = ?")
            params.append(update.description)
        if update.role is not None:
            fields.append("role = ?")
            params.append(update.role)
        if update.status is not None:
            fields.append("status = ?")
            params.append(update.status)
        if update.metadata is not None:
            fields.append("metadata = ?")
            params.append(str(update.metadata))

        if not fields:
            return await self.get_by_id(agent_id)

        params.append(agent_id)
        await self.db.execute(
            f"UPDATE agents SET {', '.join(fields)} WHERE agent_id = ?",
            tuple(params),
        )
        return await self.get_by_id(agent_id)

    async def update_credential(self, agent_id: str, credential_hash: str) -> bool:
        cursor = await self.db.execute(
            "UPDATE agents SET credential_hash = ? WHERE agent_id = ?",
            (credential_hash, agent_id),
        )
        return cursor.rowcount > 0

    async def update_last_active(self, agent_id: str) -> bool:
        now = utc_now()
        cursor = await self.db.execute(
            "UPDATE agents SET last_active_at = ? WHERE agent_id = ?",
            (now, agent_id),
        )
        return cursor.rowcount > 0

    async def delete(self, agent_id: str) -> bool:
        cursor = await self.db.execute(
            "DELETE FROM agents WHERE agent_id = ?",
            (agent_id,),
        )
        return cursor.rowcount > 0


class AgentService:
    """Agent service with credential management."""

    def __init__(self, project_db: ProjectDatabase) -> None:
        self.repo = AgentRepository(project_db)
        self.credential_manager = CredentialManager()
        self.partition_service = PartitionService(project_db)

    async def register(
        self,
        project_id: str,
        name: str,
        description: str | None,
        role: str | None,
        credential_type: str = "api_key",
    ) -> AgentCredentialResponse:
        existing = await self.repo.get_by_name(project_id, name)
        if existing:
            raise ConflictError(f"Agent with name '{name}' already exists in project")

        agent_id = str(uuid.uuid4())
        credential, credential_hash = self.credential_manager.generate_credential(project_id, name)

        data = await self.repo.create(
            agent_id=agent_id,
            project_id=project_id,
            name=name,
            description=description,
            role=role,
            credential_hash=credential_hash,
            credential_type=credential_type,
            metadata={},
        )

        # Ensure default partitions are created for this agent
        await self.partition_service.ensure_default_partitions(project_id, agent_id)

        return AgentCredentialResponse(
            agent_id=UUID(agent_id),
            project_id=UUID(project_id),
            name=name,
            description=description,
            role=role,
            credential=credential,
            credential_type=credential_type,
            status="active",
            created_at=datetime.fromisoformat(data["created_at"]),
        )

    async def get(self, project_id: str, agent_id: str) -> AgentResponse | None:
        data = await self.repo.get_by_id(agent_id)
        if not data or data["project_id"] != project_id:
            return None
        return AgentResponse(**data)

    async def list(
        self, project_id: str, status: str | None = None, limit: int = 50, offset: int = 0
    ) -> AgentListResponse:
        agents_data = await self.repo.list(project_id, status, limit, offset)
        total = await self.repo.count(project_id, status)
        agents = [AgentResponse(**a) for a in agents_data]
        return AgentListResponse(data=agents, meta={"total": total, "limit": limit, "offset": offset})

    async def update(self, project_id: str, agent_id: str, update: AgentUpdate) -> AgentResponse | None:
        agent = await self.repo.get_by_id(agent_id)
        if not agent or agent["project_id"] != project_id:
            return None
        data = await self.repo.update(agent_id, update)
        return AgentResponse(**data) if data else None

    async def suspend(self, project_id: str, agent_id: str) -> bool:
        agent = await self.repo.get_by_id(agent_id)
        if not agent or agent["project_id"] != project_id:
            return False
        return (
            await self.repo.update(
                agent_id,
                AgentUpdate(status="suspended", name=None, description=None, role=None),
            )
            is not None
        )

    async def activate(self, project_id: str, agent_id: str) -> bool:
        agent = await self.repo.get_by_id(agent_id)
        if not agent or agent["project_id"] != project_id:
            return False
        return (
            await self.repo.update(
                agent_id,
                AgentUpdate(status="active", name=None, description=None, role=None),
            )
            is not None
        )

    async def rotate_credential(self, project_id: str, agent_id: str) -> str | None:
        agent = await self.repo.get_by_id(agent_id)
        if not agent or agent["project_id"] != project_id:
            return None

        credential, credential_hash = self.credential_manager.generate_credential(project_id, agent["name"])
        await self.repo.update_credential(agent_id, credential_hash)
        return credential

    async def authenticate(self, project_id: str, credential: str) -> dict[str, Any] | None:
        """Authenticate agent by credential."""
        parts = self.credential_manager.extract_credential_parts(credential)
        if not parts:
            return None

        project_prefix, agent_name_prefix = parts

        # Look up agent by name prefix (we need to find agents whose name starts with this prefix)
        # Since we only have the first 8 chars, we'll need to search
        repo = AgentRepository(self.repo.db)
        # Get all agents in the project and check which one matches
        agents = await repo.list(project_id, status="active", limit=100, offset=0)

        for agent in agents:
            if (
                agent["name"][:CREDENTIAL_PREFIX_LENGTH] == agent_name_prefix
                and self.credential_manager.verify_credential(credential, agent["credential_hash"])
                and agent["status"] == "active"
            ):
                await repo.update_last_active(agent["agent_id"])
                return agent

        return None
