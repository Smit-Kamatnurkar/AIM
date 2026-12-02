"""AIM SDK Models - Pydantic models for AIM API."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ProjectBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, pattern=r"^[a-zA-Z0-9_-]+$")
    description: Optional[str] = Field(None, max_length=5000)
    config: dict[str, Any] = Field(default_factory=dict)


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255, pattern=r"^[a-zA-Z0-9_-]+$")
    description: Optional[str] = Field(None, max_length=5000)
    status: Optional[str] = Field(None, pattern=r"^(active|archived|deleted)$")
    config: Optional[dict[str, Any]] = None


class Project(ProjectBase):
    model_config = ConfigDict(from_attributes=True)

    project_id: UUID
    status: str
    created_at: datetime
    updated_at: datetime


class AgentBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, pattern=r"^[a-zA-Z0-9_-]+$")
    description: Optional[str] = Field(None, max_length=5000)
    role: Optional[str] = Field(None, max_length=100)
    credential_type: str = Field(default="api_key", pattern=r"^(api_key|jwt|mtls)$")


class AgentCreate(AgentBase):
    pass


class Agent(AgentBase):
    model_config = ConfigDict(from_attributes=True)

    agent_id: UUID
    project_id: UUID
    credential: Optional[str] = None  # Only present during registration
    credential_type: str
    status: str
    created_at: datetime
    last_active_at: Optional[datetime] = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class PartitionBase(BaseModel):
    name: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = Field(None, max_length=5000)
    config: dict[str, Any] = Field(default_factory=dict)


class PartitionCreate(PartitionBase):
    partition_type: str = Field(..., pattern=r"^(agent_private|project_shared)$")
    owner_agent_id: Optional[str] = None


class Partition(PartitionBase):
    model_config = ConfigDict(from_attributes=True)

    partition_id: UUID
    project_id: UUID
    owner_agent_id: Optional[UUID] = None
    partition_type: str
    visibility: str
    created_at: datetime


class MemoryBase(BaseModel):
    memory_type: str = Field(..., pattern=r"^(working|episodic|semantic|procedural)$")
    visibility: str = Field(..., pattern=r"^(agent_private|project_shared|user_global)$")
    title: Optional[str] = Field(None, max_length=500)
    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class MemoryCreate(MemoryBase):
    partition_id: str
    content: str


class MemoryUpdate(BaseModel):
    content: Optional[str] = None
    title: Optional[str] = Field(None, max_length=500)
    tags: Optional[list[str]] = None
    metadata: Optional[dict[str, Any]] = None
    change_reason: Optional[str] = None
    expected_version: int


class MemoryVersion(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    version_id: UUID
    memory_id: UUID
    version_number: int
    content: str
    content_hash: str
    change_reason: Optional[str]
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
    version: Optional[MemoryVersion] = None


class SearchRequest(BaseModel):
    project_id: str
    query: str
    partitions: Optional[list[str]] = None
    memory_types: Optional[list[str]] = None
    visibility: Optional[list[str]] = None
    tags: Optional[list[str]] = None
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    limit: int = 20
    offset: int = 0
    rank_by: str = Field(default="relevance", pattern=r"^(relevance|recency|hybrid)$")


class SearchResult(BaseModel):
    memory_id: UUID
    title: Optional[str]
    snippet: str
    memory_type: str
    partition_id: UUID
    owner_agent_id: UUID
    version: int
    score: float
    created_at: datetime
    updated_at: datetime