from __future__ import annotations

from fastapi import APIRouter, Depends, Header
from pydantic import BaseModel

from core.aim.agents.models import (
    AgentCreate,
    AgentCredentialResponse,
    AgentListResponse,
    AgentResponse,
    AgentService,
    AgentUpdate,
)
from core.aim.exceptions import AuthenticationError, NotFoundError
from core.aim.projects.models import ProjectService

router = APIRouter(prefix="/api/v1", tags=["agents"])


async def get_project_service() -> ProjectService:
    from apps.api.main import registry_db

    return ProjectService(registry_db)


async def get_agent_service(project_id: str) -> AgentService:
    from core.aim.storage import get_project_pool_manager
    from core.aim.storage.project_db import ProjectDatabase

    manager = get_project_pool_manager()
    pool = await manager.get_pool(project_id)
    project_db = ProjectDatabase(project_id)
    project_db._pool = pool
    await project_db.initialize()
    return AgentService(project_db)


async def get_current_agent(
    project_id: str = Header(..., alias="X-AIM-Project"),
    authorization: str = Header(..., alias="Authorization"),
) -> dict:
    if not authorization.startswith("Bearer "):
        raise AuthenticationError("Invalid authorization header")

    credential = authorization[7:]
    from core.aim.storage import get_project_pool_manager
    from core.aim.storage.project_db import ProjectDatabase

    manager = get_project_pool_manager()
    pool = await manager.get_pool(project_id)
    project_db = ProjectDatabase(project_id)
    project_db._pool = pool
    await project_db.initialize()

    from core.aim.agents.models import AgentService
    agent_service = AgentService(project_db)
    agent = await agent_service.authenticate(project_id, credential)

    if not agent:
        raise AuthenticationError("Invalid or expired credential")

    return agent


class RotateCredentialResponse(BaseModel):
    credential: str


@router.post("/projects/{project_id}/agents", response_model=AgentCredentialResponse, status_code=201)
async def register_agent(project_id: str, agent: AgentCreate, project_service: ProjectService = Depends(get_project_service)):
    project = await project_service.get(project_id)
    if not project:
        raise NotFoundError("Project", project_id)

    agent_service = await get_agent_service(project_id)
    return await agent_service.register(project_id, agent.name, agent.description, agent.role, agent.credential_type)


@router.get("/projects/{project_id}/agents", response_model=AgentListResponse)
async def list_agents(project_id: str, status: str | None = None, limit: int = 50, offset: int = 0, agent_service: AgentService = Depends(get_agent_service)):
    project = await get_project_service().get(project_id)
    if not project:
        raise NotFoundError("Project", project_id)
    return await agent_service.list(project_id, status, limit, offset)


@router.get("/projects/{project_id}/agents/{agent_id}", response_model=AgentResponse)
async def get_agent(project_id: str, agent_id: str, agent_service: AgentService = Depends(get_agent_service)):
    agent = await agent_service.get(project_id, agent_id)
    if not agent:
        raise NotFoundError("Agent", agent_id)
    return agent


@router.patch("/projects/{project_id}/agents/{agent_id}", response_model=AgentResponse)
async def update_agent(project_id: str, agent_id: str, update: AgentUpdate, agent_service: AgentService = Depends(get_agent_service)):
    agent = await agent_service.update(project_id, agent_id, update)
    if not agent:
        raise NotFoundError("Agent", agent_id)
    return agent


@router.post("/projects/{project_id}/agents/{agent_id}/suspend")
async def suspend_agent(project_id: str, agent_id: str, agent_service: AgentService = Depends(get_agent_service)):
    success = await agent_service.suspend(project_id, agent_id)
    if not success:
        raise NotFoundError("Agent", agent_id)
    return {"message": "Agent suspended"}


@router.post("/projects/{project_id}/agents/{agent_id}/activate")
async def activate_agent(project_id: str, agent_id: str, agent_service: AgentService = Depends(get_agent_service)):
    success = await agent_service.activate(project_id, agent_id)
    if not success:
        raise NotFoundError("Agent", agent_id)
    return {"message": "Agent activated"}


@router.post("/projects/{project_id}/agents/{agent_id}/rotate-credential", response_model=RotateCredentialResponse)
async def rotate_credential(project_id: str, agent_id: str, agent_service: AgentService = Depends(get_agent_service)):
    credential = await agent_service.rotate_credential(project_id, agent_id)
    if not credential:
        raise NotFoundError("Agent", agent_id)
    return RotateCredentialResponse(credential=credential)
