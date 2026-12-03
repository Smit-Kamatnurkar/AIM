"""AIM SDK Models - Pydantic models for AIM API."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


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


class Project(ProjectBase):
    model_config = ConfigDict(from_attributes=True)

    project_id: UUID
    status: str
    created_at: datetime
    updated_at: datetime


class AgentBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, pattern=r"^[a-zA-Z0-9_-]+$")
    description: str | None = Field(None, max_length=5000)
    role: str | None = Field(None, max_length=100)
    credential_type: str = Field(default="api_key", pattern=r"^(api_key|jwt|mtls)$")


class AgentCreate(AgentBase):
    pass


class Agent(AgentBase):
    model_config = ConfigDict(from_attributes=True)

    agent_id: UUID
    project_id: UUID
    credential: str | None = None  # Only present during registration
    credential_type: str
    status: str
    created_at: datetime
    last_active_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class PartitionBase(BaseModel):
    name: str | None = Field(None, max_length=255)
    description: str | None = Field(None, max_length=5000)
    config: dict[str, Any] = Field(default_factory=dict)


class PartitionCreate(PartitionBase):
    partition_type: str = Field(..., pattern=r"^(agent_private|project_shared)$")
    owner_agent_id: str | None = None


class Partition(PartitionBase):
    model_config = ConfigDict(from_attributes=True)

    partition_id: UUID
    project_id: UUID
    owner_agent_id: UUID | None = None
    partition_type: str
    visibility: str
    created_at: datetime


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


class MemoryVersion(BaseModel):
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


class Memory(MemoryBase):
    model_config = ConfigDict(from_attributes=True)

    memory_id: UUID
    project_id: UUID
    partition_id: UUID
    owner_agent_id: UUID
    status: str
    current_version: int
    created_at: datetime
    updated_at: datetime
    version: MemoryVersion | None = None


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