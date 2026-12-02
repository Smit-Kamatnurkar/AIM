from __future__ import annotations

from fastapi import APIRouter, Depends

from core.aim.exceptions import ConflictError, NotFoundError
from core.aim.partitions.models import (
    PartitionCreate,
    PartitionListResponse,
    PartitionResponse,
    PartitionService,
)
from core.aim.storage import get_project_pool_manager
from core.aim.storage.project_db import ProjectDatabase

router = APIRouter(prefix="/api/v1", tags=["partitions"])


async def get_partition_service(project_id: str) -> PartitionService:
    manager = get_project_pool_manager()
    pool = await manager.get_pool(project_id)
    project_db = ProjectDatabase(project_id)
    project_db._pool = pool
    await project_db.initialize()
    return PartitionService(project_db)


@router.post("/projects/{project_id}/partitions", response_model=PartitionResponse, status_code=201)
async def create_partition(project_id: str, partition: PartitionCreate, partition_service: PartitionService = Depends(get_partition_service)):
    import uuid

    if partition.partition_type == "agent_private":
        if not partition.owner_agent_id:
            from core.aim.exceptions import ValidationError
            raise ValidationError("owner_agent_id required for agent_private partition")

        existing = await partition_service.get_private(project_id, partition.owner_agent_id)
        if existing:
            raise ConflictError(f"Private partition for agent {partition.owner_agent_id} already exists")

        partition_id = str(uuid.uuid4())
        from core.aim.partitions.models import PartitionRepository
        repo = PartitionRepository(partition_service.repo.db)
        data = await repo.create(
            partition_id=partition_id,
            project_id=project_id,
            owner_agent_id=partition.owner_agent_id,
            partition_type="agent_private",
            visibility="agent_private",
            name=partition.name,
            description=partition.description,
            config=partition.config,
        )
        return PartitionResponse(**data)

    elif partition.partition_type == "project_shared":
        existing = await partition_service.get_shared(project_id)
        if existing:
            raise ConflictError(f"Shared partition for project {project_id} already exists")

        partition_id = str(uuid.uuid4())
        from core.aim.partitions.models import PartitionRepository
        repo = PartitionRepository(partition_service.repo.db)
        data = await repo.create(
            partition_id=partition_id,
            project_id=project_id,
            owner_agent_id=None,
            partition_type="project_shared",
            visibility="project_shared",
            name=partition.name,
            description=partition.description,
            config=partition.config,
        )
        return PartitionResponse(**data)

    else:
        from core.aim.exceptions import ValidationError
        raise ValidationError(f"Invalid partition_type: {partition.partition_type}")


@router.get("/projects/{project_id}/partitions", response_model=PartitionListResponse)
async def list_partitions(project_id: str, type: str | None = None, limit: int = 50, offset: int = 0, partition_service: PartitionService = Depends(get_partition_service)):
    return await partition_service.list(project_id, type, limit, offset)


@router.get("/projects/{project_id}/partitions/{partition_id}", response_model=PartitionResponse)
async def get_partition(project_id: str, partition_id: str, partition_service: PartitionService = Depends(get_partition_service)):
    partition = await partition_service.get(partition_id)
    if not partition or str(partition.project_id) != project_id:
        raise NotFoundError("Partition", partition_id)
    return partition
