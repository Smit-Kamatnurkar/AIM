from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Body, Depends, Header, Query
from pydantic import BaseModel

from core.aim.exceptions import AuthorizationError, NotFoundError, VersionConflictError
from core.aim.memories.models import (
    MemoryCreate,
    MemoryHistoryResponse,
    MemoryListResponse,
    MemoryResponse,
    MemoryService,
    MemoryUpdate,
    SearchRequest,
    SearchResponse,
)
from core.aim.partitions.models import PartitionService
from core.aim.storage import get_project_pool_manager
from core.aim.storage.project_db import ProjectDatabase

router = APIRouter(prefix="/api/v1", tags=["memories"])


async def get_memory_service(project_id: str) -> MemoryService:
    manager = get_project_pool_manager()
    pool = await manager.get_pool(project_id)
    project_db = ProjectDatabase(project_id)
    project_db._pool = pool
    await project_db.initialize()
    return MemoryService(project_db)


async def get_partition_service(project_id: str) -> PartitionService:
    manager = get_project_pool_manager()
    pool = await manager.get_pool(project_id)
    project_db = ProjectDatabase(project_id)
    project_db._pool = pool
    await project_db.initialize()
    return PartitionService(project_db)


@router.post("/projects/{project_id}/memories", response_model=MemoryResponse, status_code=201)
async def create_memory(
    project_id: str,
    memory: MemoryCreate,
    partition_service: PartitionService = Depends(get_partition_service),
    memory_service: MemoryService = Depends(get_memory_service),
    x_aim_agent: str = Header(..., alias="X-AIM-Agent"),
):
    partition = await partition_service.get(memory.partition_id)
    if not partition or str(partition.project_id) != project_id:
        raise NotFoundError("Partition", memory.partition_id)

    if partition.partition_type == "agent_private" and str(partition.owner_agent_id) != x_aim_agent:
        raise AuthorizationError("Cannot write to another agent's private partition")

    return await memory_service.create(
        project_id=project_id,
        partition_id=memory.partition_id,
        owner_agent_id=x_aim_agent,
        memory_type=memory.memory_type,
        visibility=memory.visibility,
        title=memory.title,
        content=memory.content,
        tags=memory.tags,
        metadata=memory.metadata,
    )


@router.get("/projects/{project_id}/memories/{memory_id}", response_model=MemoryResponse)
async def get_memory(
    project_id: str,
    memory_id: str,
    version: str = Query("latest"),
    memory_service: MemoryService = Depends(get_memory_service),
    partition_service: PartitionService = Depends(get_partition_service),
    x_aim_agent: str = Header(..., alias="X-AIM-Agent"),
):
    memory = await memory_service.get(memory_id, version)
    if not memory or str(memory.project_id) != project_id:
        raise NotFoundError("Memory", memory_id)
    
    # Authorization: check if agent can read this memory's partition
    partition = await partition_service.get(str(memory.partition_id))
    if not partition:
        raise NotFoundError("Partition", str(memory.partition_id))
    
    if partition.partition_type == "agent_private":
        if str(partition.owner_agent_id) != x_aim_agent:
            raise AuthorizationError("Cannot read another agent's private memory")
    elif partition.partition_type == "project_shared":
        # Any authenticated agent in the project can read shared memories
        pass
    
    return memory


@router.patch("/projects/{project_id}/memories/{memory_id}", response_model=MemoryResponse)
async def update_memory(
    project_id: str,
    memory_id: str,
    update: MemoryUpdate,
    memory_service: MemoryService = Depends(get_memory_service),
    x_aim_agent: str = Header(..., alias="X-AIM-Agent"),
):
    try:
        memory = await memory_service.update(
            memory_id=memory_id,
            owner_agent_id=x_aim_agent,
            content=update.content,
            title=update.title,
            tags=update.tags,
            metadata=update.metadata,
            change_reason=update.change_reason,
            expected_version=update.expected_version,
        )
    except VersionConflictError:
        raise

    if not memory or str(memory.project_id) != project_id:
        raise NotFoundError("Memory", memory_id)
    return memory


@router.delete("/projects/{project_id}/memories/{memory_id}")
async def delete_memory(
    project_id: str,
    memory_id: str,
    permanent: bool = Query(False),
    memory_service: MemoryService = Depends(get_memory_service),
    x_aim_agent: str = Header(..., alias="X-AIM-Agent"),
):
    memory = await memory_service.get(memory_id)
    if not memory or str(memory.project_id) != project_id:
        raise NotFoundError("Memory", memory_id)

    if permanent:
        if memory.owner_agent_id != UUID(x_aim_agent):
            raise AuthorizationError("Only owner or admin can permanently delete")
        success = await memory_service.delete(memory_id)
    else:
        success = await memory_service.archive(memory_id)

    if not success:
        raise NotFoundError("Memory", memory_id)
    return {"message": "Memory deleted" if permanent else "Memory archived"}


@router.get("/projects/{project_id}/memories", response_model=MemoryListResponse)
async def list_memories(
    project_id: str,
    partition_id: str | None = None,
    memory_type: str | None = None,
    visibility: str | None = None,
    status: str = "active",
    limit: int = 50,
    offset: int = 0,
    memory_service: MemoryService = Depends(get_memory_service),
):
    return await memory_service.list(project_id, partition_id, memory_type, visibility, status, limit, offset)


@router.get("/projects/{project_id}/memories/{memory_id}/history", response_model=MemoryHistoryResponse)
async def get_memory_history(
    project_id: str,
    memory_id: str,
    limit: int = 20,
    offset: int = 0,
    memory_service: MemoryService = Depends(get_memory_service),
):
    memory = await memory_service.get(memory_id)
    if not memory or str(memory.project_id) != project_id:
        raise NotFoundError("Memory", memory_id)
    return await memory_service.get_history(memory_id, limit, offset)


@router.post("/projects/{project_id}/memories/{memory_id}/restore", response_model=MemoryResponse)
async def restore_memory_version(
    project_id: str,
    memory_id: str,
    version_number: int,
    change_reason: str | None = None,
    memory_service: MemoryService = Depends(get_memory_service),
    x_aim_agent: str = Header(..., alias="X-AIM-Agent"),
):
    memory = await memory_service.get(memory_id)
    if not memory or str(memory.project_id) != project_id:
        raise NotFoundError("Memory", memory_id)

    restored = await memory_service.restore_version(memory_id, x_aim_agent, version_number, change_reason)
    if not restored:
        raise NotFoundError("Memory", memory_id)
    return restored


class PublishMemoryRequest(BaseModel):
    target_partition_id: str
    change_reason: str | None = None


@router.post("/projects/{project_id}/memories/{memory_id}/publish", response_model=MemoryResponse)
async def publish_memory(
    project_id: str,
    memory_id: str,
    request: PublishMemoryRequest = Body(...),
    memory_service: MemoryService = Depends(get_memory_service),
    partition_service: PartitionService = Depends(get_partition_service),
    x_aim_agent: str = Header(..., alias="X-AIM-Agent"),
):
    target = await partition_service.get(request.target_partition_id)
    if not target or str(target.project_id) != project_id:
        raise NotFoundError("Partition", request.target_partition_id)

    if target.partition_type != "project_shared":
        from core.aim.exceptions import ValidationError
        raise ValidationError("Target partition must be project_shared")

    published = await memory_service.publish(memory_id, x_aim_agent, request.target_partition_id, request.change_reason)
    if not published:
        raise NotFoundError("Memory", memory_id)
    return published


@router.post("/projects/{project_id}/search", response_model=SearchResponse)
async def search_memories(
    project_id: str,
    request: SearchRequest,
    memory_service: MemoryService = Depends(get_memory_service),
    partition_service: PartitionService = Depends(get_partition_service),
    x_aim_agent: str = Header(..., alias="X-AIM-Agent"),
):
    # Get agent's accessible partitions: their private partition + shared partition
    private_partition = await partition_service.get_private(project_id, x_aim_agent)
    shared_partition = await partition_service.get_shared(project_id)
    
    accessible_partitions = []
    if private_partition:
        accessible_partitions.append(str(private_partition.partition_id))
    if shared_partition:
        accessible_partitions.append(str(shared_partition.partition_id))
    
    # Merge with any explicitly requested partitions (intersection for security)
    if request.partitions:
        # Only allow partitions that are in both lists
        request.partitions = [p for p in request.partitions if p in accessible_partitions]
    else:
        request.partitions = accessible_partitions
    
    return await memory_service.search(request)
